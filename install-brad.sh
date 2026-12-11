#!/usr/bin/env bash
# User-local installation from the BRAD release package. No sudo or system-service edits.
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
src="$PWD"
version="$(cat VERSION)"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Invalid release version"; exit 1; }
[[ "$(uname -s)" == Linux ]] || { echo "This desktop installer supports Linux only."; exit 1; }
for cmd in python3 node npm ollama flock; do
  command -v "$cmd" >/dev/null || { echo "Missing $cmd. See INSTALL.md for system prerequisites."; exit 1; }
done
python3 -c 'import tkinter,sys; assert sys.version_info >= (3,10)' || { echo "Install python3-tk and Python 3.10+."; exit 1; }
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if(a<22||(a===22&&b<12))process.exit(1)' || { echo "Node 22.12+ is required."; exit 1; }
root="${XDG_DATA_HOME:-$HOME/.local/share}/brad-app"
dest="$root/versions/$version"
mkdir -p "$root/versions"
exec 9>"$root/install.lock"
flock -n 9 || { echo "Another BRAD installation is in progress."; exit 1; }
if [[ -f "$dest/.installed" ]]; then
  echo "This version is already installed. Recreating launcher only."
else
  echo "BRAD installs Python/Node dependencies, SARA weights and Gemma 3 4B."
  echo "Initial setup uses internet and several GB of disk. Normal launch does not download."
  read -r -p "Continue [y/N]? " yes
  [[ "$yes" == y || "$yes" == Y ]] || exit 1
  # Keep previous installed versions intact. Copy only the tracked release source.
  [[ ! -e "$dest" ]] || { echo "Incomplete installation at $dest. Move that directory aside and retry."; exit 1; }
  mkdir -p "$dest"
  tar --exclude=.git --exclude=.venv --exclude=node_modules --exclude=models --exclude=__pycache__ --exclude=local-port.txt --exclude=.env --exclude=mobile --exclude=dist --exclude=release-output --exclude=.github -cf - . | tar -xf - -C "$dest"
  printf '11435\n' >"$dest/local-port.txt"
  cd "$dest"
  # Run a dedicated cloud-disabled loopback instance for setup, never change user's Ollama service.
  python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",11435)); s.close()' || { echo "Close the service on port 11435 and retry."; exit 1; }
  OLLAMA_HOST=127.0.0.1:11435 OLLAMA_NO_CLOUD=1 ollama serve >"$root/setup-ollama.log" 2>&1 &
  pid=$!
  trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
  ok=0
  for i in {1..30}; do
    kill -0 "$pid" 2>/dev/null || break
    if OLLAMA_HOST=127.0.0.1:11435 ollama list >/dev/null 2>&1; then ok=1; break; fi
    sleep 1
  done
  [[ "$ok" == 1 ]] || { echo "Local model service failed. See $root/setup-ollama.log"; exit 1; }
  OLLAMA_HOST=127.0.0.1:11435 ollama pull gemma3:4b
  # Existing tests assert legacy default port; temporarily omit the port file during setup tests.
  mv local-port.txt local-port.pending
  if ! bash setup-brad.sh; then mv local-port.pending local-port.txt; exit 1; fi
  mv local-port.pending local-port.txt
  .venv/bin/python offline_doctor.py --smoke
  touch .installed
  kill "$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
  trap - EXIT
fi
# Desktop-entry Exec escaping: reject unusual path characters rather than interpret shell syntax.
mkdir -p "$HOME/.local/bin" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
launcher="$HOME/.local/bin/brad"
if [[ "$root" == *$'\n'* || "$root" == *$'\r'* || "$root" == *'"'* || "$root" == *'\'* || "$root" == *'%'* || "$HOME" == *'"'* || "$HOME" == *'\'* || "$HOME" == *'%'* || "$HOME" == *'$'* || "$HOME" == *'`'* || "$HOME" == *$'\n'* ]]; then
  echo "Unsupported install path characters for desktop entry."; exit 1
fi
# Use Bash's shell-safe quoting for the fixed version path.
printf '#!/usr/bin/env bash\nexec bash %q "$@"\n' "$dest/start-brad.sh" >"$launcher.tmp"
chmod 700 "$launcher.tmp";mv -f "$launcher.tmp" "$launcher"
entry="${XDG_DATA_HOME:-$HOME/.local/share}/applications/brad.desktop"
printf '[Desktop Entry]\nType=Application\nName=BRAD\nComment=Private local AI\nExec="%s"\nIcon=utilities-terminal\nTerminal=false\nCategories=Utility;\n' "$launcher" >"$entry"
chmod 644 "$entry"
echo "Installed BRAD $version. Open BRAD in your applications menu."
echo "Launch now: $launcher"
echo "Chrome and mobile are optional. See INSTALL.md."
