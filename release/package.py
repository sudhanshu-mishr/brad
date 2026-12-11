"""Assemble one versioned distribution from tracked source and built Android artifacts."""
import hashlib
import subprocess
from pathlib import Path
import zipfile
import tarfile
import shutil
import json

ROOT=Path(__file__).resolve().parents[1]
VERSION=(ROOT/"VERSION").read_text().strip()
OUT=ROOT/"release-output"
OUT.mkdir(exist_ok=True)
DEST=OUT/f"BRAD-{VERSION}-release-candidate.zip"

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def main():
    paths=[p for p in subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0") if p]
    desktop_paths=(ROOT/"desktop-files.txt").read_text().splitlines()
    if len(desktop_paths)!=len(set(desktop_paths)) or any(p not in paths for p in desktop_paths):
        raise ValueError("Desktop manifest contains duplicate or untracked paths")
    desktop=OUT/f"brad-desktop-linux-{VERSION}.tar.gz"
    chrome=OUT/f"brad-chrome-{VERSION}.zip"
    with tarfile.open(desktop,"w:gz") as t:
        for p in desktop_paths:
            source=ROOT/p
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"Unsafe desktop package member: {p}")
            t.add(source,arcname=p,recursive=False)
    with zipfile.ZipFile(chrome,"w",zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            if p.startswith("chrome-extension/") and not p.endswith(".test.cjs"):z.write(ROOT/p,p.removeprefix("chrome-extension/"))
    artifacts=[(desktop,"desktop/"+desktop.name),(chrome,"chrome/"+chrome.name)]
    for flavor in ("offline","lan"):
        apks=sorted((ROOT/f"mobile/app/build/outputs/apk/{flavor}/debug").glob("*.apk"))
        if len(apks)!=1:raise RuntimeError(f"Expected one {flavor} debug APK")
        artifacts.append((apks[0],f"android/{flavor}-debug.apk"))
    bundles=sorted((ROOT/"mobile/app/build/outputs/bundle/lanRelease").glob("*.aab"))
    if len(bundles)!=1:raise RuntimeError("Expected one LAN release AAB")
    artifacts.append((bundles[0],"android/brad-lan-release-UNSIGNED.aab"))
    for name in ("INSTALL.md","PLAY_RELEASE.md","MOBILE.md","CHROME.md","PRIVACY_DRAFT.md"):
        artifacts.append((ROOT/name,name))
    manifest={"version":VERSION,"status":"release candidate; not store-approved or hardware-verified","files":[{"path":name,"sha256":sha(p),"bytes":p.stat().st_size} for p,name in artifacts]}
    with zipfile.ZipFile(DEST,"w",zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p,name in artifacts:z.write(p,name)
        z.writestr("manifest.json",json.dumps(manifest,indent=2)+"\n")
    print(DEST)
if __name__=="__main__":main()
