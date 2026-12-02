@echo off
rem Start the Gecko overlay on Windows: double-click this file.
rem Needs Python and Node.js. The overlay starts the engine by itself.
setlocal
set "ROOT=%~dp0"
cd /d "%ROOT%backend"

set "PY="
for %%P in (python.exe py.exe) do if not defined PY (where %%P >nul 2>nul && set "PY=%%P")
if not defined PY if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY if exist "%USERPROFILE%\miniconda3\python.exe" set "PY=%USERPROFILE%\miniconda3\python.exe"
if not defined PY (
  echo Could not find Python. Install it from https://www.python.org/downloads/ and run this file again.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe (
  echo First start: setting up the Gecko engine. This takes a minute or two...
  "%PY%" -m venv .venv || (echo Could not create the Python environment. & pause & exit /b 1)
  .venv\Scripts\python.exe -m pip install -q -r requirements.txt || (echo Could not install the packages. & pause & exit /b 1)
)
set "GUIDEAI_PYTHON=%ROOT%backend\.venv\Scripts\python.exe"

where npm >nul 2>nul || (echo Could not find Node.js. Install it from https://nodejs.org and run this file again. & pause & exit /b 1)
cd /d "%ROOT%overlay"
if not exist node_modules (
  echo First start: installing the overlay. This takes a minute...
  call npm install || (echo Could not install the overlay. & pause & exit /b 1)
)
echo Gecko overlay is running. Press Ctrl+Shift+Space to check your screen. Close this window to stop.
call npm start
