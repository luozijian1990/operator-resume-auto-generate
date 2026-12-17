#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ ! -x .venv/bin/python ]; then
  for py in "${PYTHON:-python3.13}" python3.12 python3.11 python3; do
    if "$py" -c 'import sys; assert sys.version_info >= (3,10)' 2>/dev/null; then
      "$py" -m venv .venv
      break
    fi
  done
fi
[ -x .venv/bin/python ] || { echo "需要 Python 3.10 或更新版本"; exit 1; }
if ! .venv/bin/python -c 'import fastapi, uvicorn, yaml, mistune, httpx' 2>/dev/null ||
   [ web/requirements.txt -nt .venv/.installed ] || [ skills/sre-interview-practice/requirements.txt -nt .venv/.installed ]; then
  .venv/bin/python -m pip install -r web/requirements.txt
  touch .venv/.installed
fi
if [ "${1:-}" = "--setup" ]; then exit 0; fi
exec .venv/bin/python web/server.py "$@"
