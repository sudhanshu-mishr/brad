"""One-time opt-in Piper setup; dedicated environment, pinned weights, local synthesis test."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ENV=ROOT/".voice-venv"
DIR=ROOT/"models/voice"
NAME="en_US-lessac-medium.onnx"
SHA="5efe09e69902187827af646e1a6e9d269dee769f9877d17b16b1b46eeaaf019f"
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/"
def python_path():
    return ENV/("Scripts/python.exe" if os.name=="nt" else "bin/python")
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
class HTTPSOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not newurl.startswith("https://"):raise RuntimeError("Insecure model redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def download(name,dest,maximum,status):
    opener=urllib.request.build_opener(HTTPSOnly())
    with opener.open(BASE+name,timeout=60) as source,dest.open("wb") as out:
        total=0;last=-1
        while True:
            chunk=source.read(1024*1024)
            if not chunk:break
            total+=len(chunk)
            if total>maximum:raise RuntimeError("Unexpected voice download size")
            out.write(chunk)
            mb=total//(1024*1024)
            if mb//5!=last:status(f"Voice download: {mb} MiB");last=mb//5
        if total==0:raise RuntimeError("Empty voice download")
def install(status=print,play=False):
    DIR.mkdir(parents=True,exist_ok=True)
    if not python_path().is_file():
        # Prefer a supported ONNX Runtime interpreter if already installed.
        candidate=next((p for name in ("python3.12","python3.13","python3.11") if (p:=shutil.which(name))),sys.executable)
        status("Creating isolated voice environment")
        subprocess.run([candidate,"-m","venv",str(ENV)],check=True)
    py=python_path()
    status("Installing Piper neural voice runtime (one-time)")
    result=subprocess.run([str(py),"-m","pip","install","--only-binary=:all:","piper-tts==1.9.0","sounddevice>=0.5,<1"],capture_output=True,text=True,timeout=600)
    if result.returncode:raise RuntimeError("Voice runtime installation failed. A supported Python 3.11–3.13 with venv and compatible wheels is needed. "+result.stderr[-1800:])
    with tempfile.TemporaryDirectory(dir=DIR) as tmp:
        tmp=Path(tmp)
        model=DIR/NAME;config=DIR/(NAME+".json")
        if not model.is_file() or digest(model)!=SHA or not config.is_file():
            download(NAME,tmp/NAME,80*1024*1024,status)
            if digest(tmp/NAME)!=SHA:raise RuntimeError("Voice model checksum mismatch")
            download(NAME+".json",tmp/(NAME+".json"),1024*1024,status)
            data=json.loads((tmp/(NAME+".json")).read_text())
            if data.get("audio",{}).get("sample_rate")!=22050:raise RuntimeError("Unexpected voice configuration")
            os.replace(tmp/(NAME+".json"),config)
            os.replace(tmp/NAME,model)
        status("Testing actual local audio synthesis")
        cmd=[str(py),str(ROOT/"neural_voice.py"),"--check"]
        env=dict(os.environ,BRAD_VOICE_MODEL=str(model))
        result=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=90)
        if result.returncode:raise RuntimeError("Voice synthesis failed: "+result.stderr[-1500:])
        (ENV/".brad-voice-ready").write_text("piper-tts==1.9.0\n")
        if play:
            status("Playing a local voice sample")
            result=subprocess.run([str(py),str(ROOT/"neural_voice.py")],input="Hello, I am BRAD. Your personal intelligence is ready.",text=True,capture_output=True,env=env,timeout=60)
            if result.returncode:raise RuntimeError("Voice installed and synthesis passed, but audio playback failed: "+result.stderr[-1200:])
    return "Neural voice installed and local synthesis verified. No internet needed for speech."
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--play",action="store_true")
    try:print(install(play=parser.parse_args().play))
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:print(str(exc),file=sys.stderr);sys.exit(1)
