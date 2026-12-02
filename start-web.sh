#!/usr/bin/env bash
# Start the GUIDEAi engine and web app on Mac or Linux, then open http://localhost:8787
set -e
cd "$(dirname "$0")/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  ./.venv/bin/pip install -q -r requirements.txt
fi
echo "GUIDEAi is running: open http://localhost:8787  (Ctrl+C to stop)"
./.venv/bin/python -m uvicorn guideai.server:app --port 8787
