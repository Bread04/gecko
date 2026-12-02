@echo off
rem Start Gecko on Windows: double-click this file.
rem It finds Python (including Anaconda), installs what it needs the first time,
rem starts the engine and opens http://localhost:8787 in your browser.
setlocal
cd /d "%~dp0backend"

set "PY="
for %%P in (python.exe py.exe) do if not defined PY (where %%P >nul 2>nul && set "PY=%%P")
if not defined PY if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY if exist "%USERPROFILE%\miniconda3\python.exe" set "PY=%USERPROFILE%\miniconda3\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY (
  echo Could not find Python. Install it from https://www.python.org/downloads/ and run this file again.
  pause
  exit /b 1
)

if not exist .venv\Scripts\python.exe (
  echo First start: setting up Gecko. This takes a minute or two...
  "%PY%" -m venv .venv || (echo Could not create the Python environment. & pause & exit /b 1)
  .venv\Scripts\python.exe -m pip install -q --upgrade pip
  .venv\Scripts\python.exe -m pip install -q -r requirements.txt || (echo Could not install the packages. Check your internet connection. & pause & exit /b 1)
)

echo.
echo Gecko is starting at http://localhost:8787
echo Keep this window open while you use Gecko. Close it to stop.
echo.
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://localhost:8787"
.venv\Scripts\python.exe -m uvicorn guideai.server:app --port 8787
pause
