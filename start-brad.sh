#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ ! -x .venv/bin/python ]]; then
  echo "Run bash setup-brad.sh once while online." >&2; exit 1
fi
umask 077
log_dir="${XDG_STATE_HOME:-$HOME/.local/state}/brad"
mkdir -p "$log_dir"
local_host="$(.venv/bin/python -c 'from local_runtime import BASE; print(BASE.removeprefix("http://"))')"
check_local() { .venv/bin/python -c 'from local_runtime import local_request; local_request("GET","/api/tags")' >/dev/null 2>&1; }
own_pid=""
cleanup() { if [[ -n "$own_pid" ]]; then kill "$own_pid" 2>/dev/null || true; wait "$own_pid" 2>/dev/null || true; fi; }
trap cleanup EXIT
if [[ -f .installed && -f local-port.txt ]]; then
  # Installed editions use their own local process; never trust an unknown listener.
  root="$(cd ../.. && pwd)"
  exec 8>"$root/engine.lock"
  if ! flock -n 8; then
    .venv/bin/python -c 'import tkinter as tk; from tkinter import messagebox; r=tk.Tk(); r.withdraw(); messagebox.showinfo("BRAD","BRAD is already running or updating."); r.destroy()' || true
    exit 0
  fi
  if ! .venv/bin/python -c 'import socket,sys; s=socket.socket(); s.bind(("127.0.0.1",int(sys.argv[1].rsplit(":",1)[1]))); s.close()' "$local_host"; then
    .venv/bin/python -c 'import tkinter as tk; from tkinter import messagebox; r=tk.Tk(); r.withdraw(); messagebox.showerror("BRAD","The dedicated local AI port is occupied. Close the other service, then relaunch."); r.destroy()' || true
    exit 1
  fi
  export OLLAMA_MODELS="$root/models"
fi
if ! check_local; then
  if command -v ollama >/dev/null; then
    OLLAMA_HOST="$local_host" OLLAMA_NO_CLOUD=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 OLLAMA_KEEP_ALIVE=10m ollama serve >"$log_dir/ollama.log" 2>&1 &
    own_pid=$!
    for _ in {1..15}; do
      if ! kill -0 "$own_pid" 2>/dev/null; then break; fi
      if check_local; then break; fi
      sleep 1
    done
  fi
fi
if [[ -f .installed && -f local-port.txt && ( -z "$own_pid" || ! -d "/proc/$own_pid" ) ]]; then
  echo "Could not start BRAD's dedicated local model process. See $log_dir/ollama.log" >&2
  exit 1
fi
.venv/bin/python brad_desktop.py
