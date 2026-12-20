@echo off
setlocal
pushd "%~dp0.."
if not exist ".venv\Scripts\pythonw.exe" (
  echo Speech Engine requires the project's Python environment. See Speech\GUIDE.md.
  pause
  popd
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m Speech.engine app
popd
