#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ ! -x .venv/bin/python ]]; then
  echo "Run bash setup-brad.sh once while online." >&2
  exit 1
fi
local_host="$(.venv/bin/python -c 'from local_runtime import BASE; print(BASE.removeprefix("http://"))')"
check_local() { .venv/bin/python -c 'from local_runtime import local_request; local_request("GET","/api/tags")' >/dev/null 2>&1; }
own_pid=""
cleanup() { if [[ -n "$own_pid" ]]; then kill "$own_pid" 2>/dev/null || true; wait "$own_pid" 2>/dev/null || true; fi; }
trap cleanup EXIT
if ! check_local; then
  if command -v ollama >/dev/null; then
    umask 077
    log_dir="${XDG_STATE_HOME:-$HOME/.local/state}/brad"
    mkdir -p "$log_dir"
    OLLAMA_HOST="$local_host" OLLAMA_NO_CLOUD=1 ollama serve >"$log_dir/ollama.log" 2>&1 &
    own_pid=$!
    for _ in {1..15}; do
      if check_local; then break; fi
      if ! kill -0 "$own_pid" 2>/dev/null; then break; fi
      sleep 1
    done
  fi
fi
.venv/bin/python brad_desktop.py
