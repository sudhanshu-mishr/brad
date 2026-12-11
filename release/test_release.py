import io
import json
import hashlib
from pathlib import Path
import subprocess
import tempfile
import tarfile
import unittest
import zipfile
import os
import struct

from verify_android import check_elf
from verify_package import verify

ROOT=Path(__file__).resolve().parents[1]

class ReleaseTests(unittest.TestCase):
    def test_manifest_source_files_present(self):
        paths=(ROOT/"desktop-files.txt").read_text().splitlines()
        self.assertEqual(len(paths),len(set(paths)))
        self.assertIn("sara/audio.test.mjs",paths)
        self.assertIn("desktop-files.txt",paths)
        for p in paths:
            self.assertTrue((ROOT/p).is_file(),p)
            self.assertFalse(Path(p).is_absolute() or ".." in Path(p).parts)
        self.assertNotIn("release-output",paths)

    def test_elf_gate(self):
        data=bytearray(120);data[:6]=b"\x7fELF\x02\x01"
        struct.pack_into("<Q",data,32,64)
        struct.pack_into("<HH",data,54,56,1)
        struct.pack_into("<I",data,64,1)
        struct.pack_into("<Q",data,112,16384)
        check_elf(data)
        struct.pack_into("<Q",data,112,4096)
        with self.assertRaises(ValueError):check_elf(data)

    def test_build_retry(self):
        for transient in (True,False):
            with self.subTest(transient=transient),tempfile.TemporaryDirectory() as d:
                p=Path(d)
                (p/"gradle").write_text('#!/bin/sh\necho x >> "$BRAD_COUNTER"\nif [ "$(wc -l < "$BRAD_COUNTER")" = 1 ]; then echo "$BRAD_FAKE_ERROR"; exit 1; fi\nexit 0\n')
                (p/"sleep").write_text("#!/bin/sh\nexit 0\n")
                for file in ("gradle","sleep"):(p/file).chmod(0o755)
                env=dict(os.environ,PATH=str(p)+":"+os.environ["PATH"],BRAD_COUNTER=str(p/"count"),BRAD_BUILD_LOG_DIR=str(p/"logs"),BRAD_FAKE_ERROR="Received status code 429" if transient else "Java compilation error")
                run=subprocess.run(["bash",str(ROOT/"release/build-android.sh")],env=env,capture_output=True,text=True)
                self.assertEqual(run.returncode,0 if transient else 1,run.stdout+run.stderr)
                self.assertEqual(len((p/"count").read_text().splitlines()),2 if transient else 1)

    def test_package_verification(self):
        version="0.4.1"
        desktop_members={"install-brad.sh":b"install","start-brad.sh":b"start","setup-brad.sh":b"setup","VERSION":version.encode(),"sara/package.json":b"{}","sara/audio.test.mjs":b"test"}
        desktop_members["desktop-files.txt"]=("\n".join(list(desktop_members)+["desktop-files.txt"])+"\n").encode()
        dt=io.BytesIO()
        with tarfile.open(fileobj=dt,mode="w:gz") as t:
            for name,data in desktop_members.items():
                info=tarfile.TarInfo(name);info.size=len(data);t.addfile(info,io.BytesIO(data))
        ch=io.BytesIO()
        with zipfile.ZipFile(ch,"w") as z:z.writestr("manifest.json",json.dumps({"version":version}))
        members={"android/offline-debug.apk":b"apk","android/lan-debug.apk":b"apk","android/brad-lan-release-UNSIGNED.aab":b"aab",f"desktop/brad-desktop-linux-{version}.tar.gz":dt.getvalue(),f"chrome/brad-chrome-{version}.zip":ch.getvalue()}
        members.update({name:b"doc" for name in ("INSTALL.md","PLAY_RELEASE.md","MOBILE.md","CHROME.md","PRIVACY_DRAFT.md")})
        manifest={"version":version,"files":[{"path":name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()} for name,data in members.items()]}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"release.zip"
            for tamper in (False,True):
                with zipfile.ZipFile(p,"w") as z:
                    for name,data in members.items():z.writestr(name,b"tampered" if tamper and name=="INSTALL.md" else data)
                    z.writestr("manifest.json",json.dumps(manifest))
                if tamper:
                    with self.assertRaises(ValueError):verify(p)
                else:verify(p)
