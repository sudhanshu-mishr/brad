"""Verify all release manifest entries, sizes and SHA-256 before distribution."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile
import io
import zipfile

def verify(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)):
            raise ValueError("Duplicate package paths")
        manifest=json.loads(z.read("manifest.json"))
        version=manifest["version"]
        required={"android/offline-debug.apk","android/lan-debug.apk","android/brad-lan-release-UNSIGNED.aab",
                  f"desktop/brad-desktop-linux-{version}.tar.gz",f"chrome/brad-chrome-{version}.zip","INSTALL.md","PLAY_RELEASE.md","MOBILE.md","CHROME.md","PRIVACY_DRAFT.md"}
        entries=manifest["files"]
        if len(entries)!=len(required) or {x["path"] for x in entries}!=required or set(names)!=required|{"manifest.json"}:
            raise ValueError("Missing or unexpected release entries")
        for item in entries:
            name=item["path"]
            p=PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts:
                raise ValueError("Unsafe member")
            sha=hashlib.sha256()
            size=0
            with z.open(name) as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b""):
                    sha.update(chunk);size+=len(chunk)
            if size!=item["bytes"] or sha.hexdigest()!=item["sha256"]:
                raise ValueError(f"Package checksum mismatch: {name}")
        with tarfile.open(fileobj=io.BytesIO(z.read(f"desktop/brad-desktop-linux-{version}.tar.gz")),mode="r:gz") as t:
            members=t.getmembers()
            for m in members:
                p=PurePosixPath(m.name)
                if not m.isfile() or p.is_absolute() or ".." in p.parts:
                    raise ValueError("Unsafe desktop archive member")
            actual=[m.name for m in members]
            listed=t.extractfile("desktop-files.txt").read().decode().splitlines()
            if len(actual)!=len(set(actual)) or set(actual)!=set(listed):
                raise ValueError("Desktop archive does not match manifest")
            if not {"install-brad.sh","start-brad.sh","setup-brad.sh","VERSION","sara/package.json","sara/audio.test.mjs"}<=set(actual):
                raise ValueError("Missing installer prerequisites")
            if t.extractfile("VERSION").read().decode().strip()!=version:
                raise ValueError("Desktop version mismatch")
        with zipfile.ZipFile(io.BytesIO(z.read(f"chrome/brad-chrome-{version}.zip"))) as c:
            if json.loads(c.read("manifest.json"))["version"]!=version:
                raise ValueError("Chrome version mismatch")
    print(f"{path}: unified package manifest, checksums, versions and desktop contents verified")

if __name__=="__main__":
    for path in sys.argv[1:]:verify(Path(path))
