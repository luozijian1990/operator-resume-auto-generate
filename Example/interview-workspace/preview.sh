#!/bin/sh
# Run a disposable copy, separate from private applications and v1 interviews.
set -eu
cd "$(dirname "$0")/../.."
./run.sh --setup
exec .venv/bin/python Example/interview-workspace/preview.py "$@"
