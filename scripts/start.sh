#!/usr/bin/env bash
# Windows launcher entry point. Python handles the remaining dependencies.
set -e
cd -- "$(dirname -- "$0")/.."
if ! command -v python3 >/dev/null; then
    echo "Python 3 is required. Ubuntu may request your sudo password."
    apt=(apt-get -o Acquire::Retries=0 -o Acquire::http::Timeout=10 -o Acquire::https::Timeout=10)
    if (( EUID != 0 )); then apt=(sudo "${apt[@]}"); fi
    "${apt[@]}" update
    "${apt[@]}" install -y --no-remove python3 python3-venv python3-pip
fi
exec python3 scripts/launch.py "$@"
