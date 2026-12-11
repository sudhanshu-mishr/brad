"""Small platform-neutral source distribution; excludes runtime/model weights."""
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    version=(ROOT/"VERSION").read_text().strip()
    dest=ROOT/"release-output";dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest/f"BRAD-desktop-bootstrap-{version}.zip","w",zipfile.ZIP_DEFLATED) as z:
        for name in (ROOT/"desktop-files.txt").read_text().splitlines():
            p=ROOT/name
            if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(ROOT):raise ValueError("Unsafe package source")
            z.write(p,name)
    print("Created platform-neutral bootstrap. No model or runtime binaries embedded.")
if __name__=="__main__":main()
