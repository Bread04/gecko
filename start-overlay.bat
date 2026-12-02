@echo off
rem Start the floating GUIDEAi buddy (it starts the engine too) on Windows.
set ROOT=%~dp0
cd /d "%ROOT%backend"
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\pip install -q -r requirements.txt
)
set GUIDEAI_PYTHON=%ROOT%backend\.venv\Scripts\python.exe
cd /d "%ROOT%overlay"
if not exist node_modules call npm install
call npm start
