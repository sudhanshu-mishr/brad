#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ ! -x .venv/bin/python ]]; then echo "Run setup-brad.sh first." >&2; exit 1; fi
if ! command -v openssl >/dev/null; then echo "Install openssl first." >&2; exit 1; fi
exec .venv/bin/python mobile_server.py "$@"
