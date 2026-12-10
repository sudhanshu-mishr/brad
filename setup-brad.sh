#!/usr/bin/env bash
# Explicit one-time online setup. Never invoked by the runtime launcher.
set -euo pipefail
cd -- "$(dirname -- "$0")"
python3 -c 'import tkinter; import sys; assert sys.version_info >= (3,10), "Python 3.10+ needed"' || { echo "Install python3-tk and Python 3.10+." >&2; exit 1; }
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if(a<22 || (a===22 && b<12)) process.exit(1)' || { echo "Install Node.js 22.12+." >&2; exit 1; }
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm install --prefix sara --no-audit --no-fund
.venv/bin/python sara/install_model.py
.venv/bin/python -m unittest discover -s tests
npm --prefix sara test
npm --prefix sara run check
echo "Dependencies installed. Configure Ollama cloud disable and pull gemma3:4b once (OFFLINE.md). Then bash start-brad.sh."
