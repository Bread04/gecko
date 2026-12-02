#!/usr/bin/env bash
# Start the floating GUIDEAi buddy (it starts the engine too) on Mac or Linux.
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  ./.venv/bin/pip install -q -r requirements.txt
fi
export GUIDEAI_PYTHON="$ROOT/backend/.venv/bin/python"
cd "$ROOT/overlay"
[ -d node_modules ] || npm install
npm start
