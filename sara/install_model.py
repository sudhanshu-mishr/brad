"""Explicit one-time, checksum-verified installation of SARA's original Swift assets."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / "models" / "sara-hinglish-swift-6118804"
MANIFEST = json.loads((HERE / "swift-pinned.json").read_text())
SOURCES = [
    "https://huggingface.co/" + MANIFEST["repo"] + "/resolve/" + MANIFEST["revision"] + "/",
    "https://sara-hinglish-studio.vercel.app/models/speech/sara-hinglish-swift-6118804/",
    "https://sara-hinglish-studio-hctdp1h7e-msudhanshu416-1703s-projects.vercel.app/models/speech/sara-hinglish-swift-6118804/",
]

def valid(path, entry):
    try:
        if path.stat().st_size != entry["bytes"]:
            return False
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest() == entry["sha256"]
    except OSError:
        return False

def install():
    for entry in MANIFEST["files"]:
        relative = Path(entry["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Invalid asset path")
        dest = MODEL / relative
        if valid(dest, entry):
            print("Verified:", relative, flush=True)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        for base in SOURCES:
            try:
                request = urllib.request.Request(base + entry["path"], headers={"User-Agent": "BRAD-SARA-local/1.0"})
                with urllib.request.urlopen(request, timeout=120) as response, tmp.open("wb") as out:
                    total = 0
                    while chunk := response.read(1024 * 1024):
                        total += len(chunk)
                        if total > entry["bytes"]:
                            raise ValueError("Asset exceeds pinned size")
                        out.write(chunk)
                if not valid(tmp, entry):
                    raise ValueError("Asset checksum mismatch")
                tmp.replace(dest)
                print("Verified:", relative, flush=True)
                break
            except (OSError, ValueError) as exc:
                tmp.unlink(missing_ok=True)
                print(f"{relative}: {exc}", file=sys.stderr)
        else:
            raise RuntimeError(f"Could not recover exact asset: {relative}. Retry while online.")
    print("All pinned SARA Swift assets verified. Offline voice inference is ready to test.")

if __name__ == "__main__":
    install()
