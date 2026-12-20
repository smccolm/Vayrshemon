@echo off
setlocal
pushd "%~dp0.."
if not exist ".venv\Scripts\pythonw.exe" goto failed
".venv\Scripts\python.exe" -m Speech.book_player index --audition
if errorlevel 1 goto failed
start "" ".venv\Scripts\pythonw.exe" -m Speech.book_player open --audition
popd
exit /b 0
:failed
echo Check the project environment and the prepared Paradise Lost recordings.
pause
popd
exit /b 1
