"""Small source bootstrap for Windows, macOS and Linux. Explicit setup; no runtime downloads."""
import argparse,contextlib,json,os,platform,shutil,socket,subprocess,sys,time,urllib.request
from pathlib import Path
from hardware import PROFILES,VISION_MODEL,device_info
FAST_VARIANTS={"int4":"qwen2.5:1.5b-instruct-q4_K_M","int8":"qwen2.5:1.5b-instruct-q8_0"}

ROOT=Path(__file__).resolve().parent
CONFIG=ROOT/"brad-profile.json"
PORT=11435

def env_python():
    return ROOT/".venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")

def check_program(name):
    p=shutil.which(name)
    if not p and name=="ollama" and os.name=="nt":
        candidate=Path(os.environ.get("LOCALAPPDATA",""))/"Programs/Ollama/ollama.exe"
        if candidate.is_file():p=str(candidate)
    if not p:raise RuntimeError("Install "+name+" from its official distribution and reopen the launcher.")
    return p

def call(args,env=None):
    subprocess.run([str(x) for x in args],cwd=ROOT,env=env,check=True)

def app_data():
    if os.name=="nt":
        return Path(os.environ.get("LOCALAPPDATA",Path.home()/"AppData/Local"))/"BRAD"
    if platform.system()=="Darwin":return Path.home()/"Library/Application Support/BRAD"
    return Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local/share"))/"brad-app"

@contextlib.contextmanager
def engine():
    data=app_data();data.mkdir(parents=True,exist_ok=True)
    lock=(data/"portable-engine.lock").open("a+b")
    try:
        lock.seek(0,2)
        if lock.tell()==0:lock.write(b"0");lock.flush()
        lock.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        with socket.socket() as s:
            try:s.bind(("127.0.0.1",PORT))
            except OSError as exc:raise RuntimeError("BRAD's dedicated port is busy; close the other instance.") from exc
        env=dict(os.environ,OLLAMA_HOST=f"127.0.0.1:{PORT}",OLLAMA_MODELS=str(data/"models"),OLLAMA_NO_CLOUD="1",OLLAMA_MAX_LOADED_MODELS="1",OLLAMA_NUM_PARALLEL="1",OLLAMA_KEEP_ALIVE="10m")
        ollama=check_program("ollama")
        with (data/"engine.log").open("ab") as log:
            p=subprocess.Popen([ollama,"serve"],env=env,stdout=log,stderr=log,cwd=ROOT)
            try:
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                for _ in range(60):
                    if p.poll() is not None:raise RuntimeError("Local engine stopped; see "+str(data/"engine.log"))
                    try:
                        with opener.open(f"http://127.0.0.1:{PORT}/api/tags",timeout=1) as response:
                            if response.status==200:break
                    except OSError:pass
                    time.sleep(.5)
                else:raise RuntimeError("Local engine startup timed out")
                yield env,ollama
            finally:
                if p.poll() is None:
                    p.terminate()
                    try:p.wait(timeout=10)
                    except subprocess.TimeoutExpired:p.kill();p.wait()
    finally:lock.close()

def setup(profile,voice,vision,fast_quant=None,cpu_only=False):
    info=device_info()
    profile=profile or info["recommended"]
    spec=PROFILES[profile]
    print(json.dumps(info,indent=2))
    print("Selected:",spec["model"],"approximate download:",spec["download_mb"],"MB")
    fast_model=FAST_VARIANTS.get(fast_quant)
    print("Voice:",voice,"Vision:",vision,"Fast model:",fast_model or "existing model only","CPU only:",cpu_only,". Setup downloads dependencies and models once.")
    if input("Continue? [y/N] ").strip().lower()!="y":return
    check_program("ollama")
    import tkinter
    if sys.version_info<(3,10):raise RuntimeError("Python 3.10+ required")
    if info["free_gib"]<4:raise RuntimeError("Free at least 4 GiB before setup; larger profiles need more.")
    if not env_python().is_file():call([sys.executable,"-m","venv",ROOT/".venv"])
    py=env_python()
    call([py,"-m","pip","install","-r","requirements.txt"])
    if voice:
        node=check_program("node")
        npm=check_program("npm.cmd" if os.name=="nt" else "npm")
        call([node,"-e",'const [a,b]=process.versions.node.split(".").map(Number);if(a<22||(a===22&&b<12))process.exit(1)'])
        call([npm,"install","--prefix","sara","--no-audit","--no-fund"])
        call([py,"sara/install_model.py"])
    (ROOT/"local-port.txt").write_text(str(PORT)+"\n")
    with engine() as (env,ollama):
        for model in sorted({spec["model"]}|({VISION_MODEL} if vision else set())|({fast_model} if fast_model else set())):
            result=subprocess.run([ollama,"show",model],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if result.returncode:call([ollama,"pull",model],env)
        env["BRAD_MODEL"]=spec["model"]
        env["BRAD_CPU_ONLY"]="1" if cpu_only else "0"
        call([py,"offline_doctor.py","--text-only","--smoke"],env)
        if voice:call([py,"-c","from sara_voice import require_setup;require_setup()"],env)
    tmp=CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps({"profile":profile,"model":spec["model"],"voice":voice,"vision":vision,"fast_model":fast_model,"cpu_only":cpu_only}))
    tmp.replace(CONFIG)
    print("Setup complete. Run the same launcher again to open BRAD offline.")

def run():
    if not CONFIG.is_file() or not env_python().is_file():raise RuntimeError("Run setup first.")
    profile=json.loads(CONFIG.read_text())
    if profile["model"] not in {p["model"] for p in PROFILES.values()}:raise ValueError("Invalid installed profile")
    with engine() as (env,ollama):
        env["BRAD_MODEL"]=profile["model"]
        env["BRAD_FAST_MODEL"]=profile.get("fast_model") or ""
        env["BRAD_CPU_ONLY"]="1" if profile.get("cpu_only") else "0"
        call([env_python(),"brad_desktop.py"],env)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=("setup","run","device","auto"),default="auto",nargs="?")
    p.add_argument("--profile",choices=PROFILES)
    p.add_argument("--voice",action="store_true")
    p.add_argument("--vision",action="store_true")
    p.add_argument("--fast-quant",choices=FAST_VARIANTS,help="Explicit optional INT4/INT8 fast model download")
    p.add_argument("--cpu-only",action="store_true")
    a=p.parse_args()
    try:
        if a.command=="device":print(json.dumps(device_info(),indent=2))
        elif a.command=="setup" or a.command=="auto" and not CONFIG.exists():
            setup(a.profile,a.voice,a.vision,a.fast_quant,a.cpu_only)
            if a.command=="auto" and CONFIG.exists():run()
        else:run()
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:
        print("BRAD:",exc,file=sys.stderr);return 1
    return 0
if __name__=="__main__":sys.exit(main())
