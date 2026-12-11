"""Per-user native messaging registration for one explicit extension ID."""
import argparse,json,os,re,shlex,tempfile,platform
from pathlib import Path
ROOT=Path(__file__).resolve().parent
HOST="com.brad.local"

def atomic(path,text,mode):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".brad-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f: f.write(text)
        os.chmod(tmp,mode)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def register(extension_id,config,root=ROOT):
    if not re.fullmatch(r"[a-p]{32}",extension_id): raise ValueError("Copy the 32-letter extension ID from chrome://extensions")
    root=root.resolve()
    python=root/".venv/bin/python"
    host=root/"chrome_host.py"
    if not python.is_file() or not host.is_file(): raise ValueError("Run setup-brad.sh first")
    wrapper=config/"brad-native"/"run-host"
    atomic(wrapper,"#!/bin/sh\nexec "+shlex.quote(str(python))+" "+shlex.quote(str(host))+' "$@"\n',0o700)
    manifest={"name":HOST,"description":"BRAD local companion","path":str(wrapper.resolve()),"type":"stdio","allowed_origins":["chrome-extension://"+extension_id+"/"]}
    path=config/"NativeMessagingHosts"/(HOST+".json")
    atomic(path,json.dumps(manifest,indent=2)+"\n",0o600)
    return path

BROWSERS={"chrome":"google-chrome","chromium":"chromium","brave":"BraveSoftware/Brave-Browser","edge":"microsoft-edge","vivaldi":"vivaldi","opera":"opera"}
def browser_configs():
    if platform.system()!="Linux":return {}
    root=Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))
    return {name:root/path for name,path in BROWSERS.items()}
def register_all(extension_id):
    configs=browser_configs()
    if not configs:raise ValueError("Automatic native host registration currently supports Linux.")
    return [register(extension_id,p) for p in configs.values() if p.is_dir()]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("extension_id",nargs="?")
    p.add_argument("--chromium",action="store_true")
    p.add_argument("--browser",choices=BROWSERS,default="chrome")
    p.add_argument("--all",action="store_true")
    p.add_argument("--uninstall",action="store_true")
    args=p.parse_args()
    configs=browser_configs()
    if not configs:p.error("Linux registration only")
    config=configs["chromium" if args.chromium else args.browser]
    if args.uninstall:
        for path in (config/"NativeMessagingHosts"/(HOST+".json"),config/"brad-native"/"run-host"): path.unlink(missing_ok=True)
        print("Native host removed.")
        return
    if not args.extension_id: p.error("Provide the extension ID")
    try:
        if args.all:
            if args.uninstall:p.error("Select a single browser for uninstall")
            for path in register_all(args.extension_id):print("Registered:",path)
        else:print("Registered:",register(args.extension_id,config))
    except (OSError,ValueError) as exc: p.error(str(exc))
    print("Open the BRAD side panel and click Reconnect.")
if __name__=="__main__": main()
