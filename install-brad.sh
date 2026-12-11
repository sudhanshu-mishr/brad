#!/usr/bin/env bash
# Resumable, versioned, user-local Linux installation. No root service edits.
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
src="$PWD"
version="$(cat VERSION)"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Invalid release version"; exit 1; }
[[ "$(uname -s)" == Linux ]] || { echo "This installer supports Linux only."; exit 1; }
for cmd in python3 node npm ollama flock sha256sum tar espeak-ng; do
  command -v "$cmd" >/dev/null || { echo "Missing $cmd. See INSTALL.md."; exit 1; }
done
python3 -c 'import tkinter,sys; assert sys.version_info >= (3,10)' || { echo "Install python3-tk and Python 3.10+."; exit 1; }
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if(a<22||(a===22&&b<12))process.exit(1)' || { echo "Node 22.12+ is required."; exit 1; }
root="${XDG_DATA_HOME:-$HOME/.local/share}/brad-app"
dest="$root/versions/$version"
launcher="$HOME/.local/bin/brad"
# Reject characters that need special Desktop Entry Exec escaping.
if [[ "$root" != /* || "$root" == *$'\n'* || "$root" == *$'\r'* || "$root" == *'"'* || "$root" == *'\'* || "$root" == *'%'* || "$launcher" == *'"'* || "$launcher" == *'\'* || "$launcher" == *'%'* || "$launcher" == *'$'* || "$launcher" == *'`'* || "$launcher" == *$'\n'* || "$launcher" == *$'\r'* ]]; then
  echo "Unsupported installation path. Use a normal absolute home directory."; exit 1
fi
mkdir -p "$root/versions" "$root/models"
exec 9>"$root/install.lock"
flock -n 9 || { echo "Another BRAD installation is in progress."; exit 1; }
# Copy only the release's explicit source manifest. Never copy arbitrary files from the checkout.
source_id="$(
  python3 - <<'PY'
from pathlib import Path
import hashlib
root=Path.cwd()
digest=hashlib.sha256()
for raw in (root/"desktop-files.txt").read_text().splitlines():
    p=Path(raw)
    if not raw or p.is_absolute() or ".." in p.parts:
        raise SystemExit("Invalid desktop file manifest")
    file=root/p
    if file.is_symlink() or not file.is_file() or not file.resolve().is_relative_to(root):
        raise SystemExit("Missing or unsafe release file: "+raw)
    digest.update(raw.encode()+b"\0"+hashlib.sha256(file.read_bytes()).digest())
print(digest.hexdigest())
PY
)"
if [[ -f "$dest/.source-id" && "$(cat "$dest/.source-id")" != "$source_id" ]]; then
  echo "A different source build uses version $version. Keep the existing install; use a new version."; exit 1
fi
if [[ -f "$dest/.installed" && -f "$dest/.source-id" ]]; then
  echo "BRAD $version is already installed. Refreshing application launcher."
else
  echo "BRAD $version installs the local AI engine, SARA and Python/Node dependencies."
  echo "Initial setup uses internet and several GB of disk; normal launch does not download."
  if [[ -f "$dest/.source-id" ]]; then echo "Resuming incomplete setup; existing downloads are reused."; fi
  read -r -p "Continue [y/N]? " yes
  [[ "$yes" == y || "$yes" == Y ]] || exit 1
  # The same dedicated engine is shared between installed versions, but not an unknown Ollama service.
  exec 8>"$root/engine.lock"
  flock -n 8 || { echo "Close the running BRAD desktop before updating."; exit 1; }
  if [[ -e "$dest" && ! -f "$dest/.source-id" ]]; then
    echo "Unrecognized installation directory $dest; move it aside without deleting your data."; exit 1
  fi
  mkdir -p "$dest"
  printf '%s\n' "$source_id" >"$dest/.source-id"
  if [[ "$src" != "$dest" ]]; then
    tar -T desktop-files.txt --no-recursion -cf - | tar -xf - -C "$dest"
  fi
  cd "$dest"
  printf '11435\n' >local-port.txt
  python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",11435)); s.close()' || { echo "Port 11435 is occupied. Close the other service and retry."; exit 1; }
  OLLAMA_HOST=127.0.0.1:11435 OLLAMA_MODELS="$root/models" OLLAMA_NO_CLOUD=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 OLLAMA_KEEP_ALIVE=10m ollama serve >"$root/setup-ollama.log" 2>&1 &
  pid=$!
  trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
  ok=0
  for i in {1..30}; do
    kill -0 "$pid" 2>/dev/null || break
    if OLLAMA_HOST=127.0.0.1:11435 ollama list >/dev/null 2>&1; then ok=1; break; fi
    sleep 1
  done
  [[ "$ok" == 1 ]] || { echo "Local model service failed. See $root/setup-ollama.log"; exit 1; }
  if ! OLLAMA_HOST=127.0.0.1:11435 ollama show gemma3:4b >/dev/null 2>&1; then
    OLLAMA_HOST=127.0.0.1:11435 ollama pull gemma3:4b
  else echo "Gemma model already present."; fi
  # pip, npm and the pinned SARA installer reuse verified existing artifacts.
  bash setup-brad.sh
  BRAD_MODEL=gemma3:4b .venv/bin/python offline_doctor.py --smoke
  touch .installed
  kill "$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
  trap - EXIT
fi
# Only a completed install may become the active application.
mkdir -p "$HOME/.local/bin" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
printf '#!/usr/bin/env bash\nexec bash %q "$@"\n' "$dest/start-brad.sh" >"$launcher.tmp"
chmod 700 "$launcher.tmp";mv -f "$launcher.tmp" "$launcher"
entry="${XDG_DATA_HOME:-$HOME/.local/share}/applications/brad.desktop"
printf '[Desktop Entry]\nType=Application\nName=BRAD\nComment=Private local AI\nExec="%s"\nIcon=utilities-terminal\nTerminal=false\nCategories=Utility;\n' "$launcher" >"$entry.tmp"
chmod 644 "$entry.tmp";mv -f "$entry.tmp" "$entry"
echo "Installed BRAD $version. Launch from the applications menu or $launcher."
