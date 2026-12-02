@echo off
rem Start the GUIDEAi engine and web app on Windows, then open http://localhost:8787
cd /d "%~dp0backend"
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\pip install -q -r requirements.txt
)
echo GUIDEAi is running: open http://localhost:8787  (Ctrl+C to stop)
.venv\Scripts\python -m uvicorn guideai.server:app --port 8787
