@echo off
rem Makes and checks every battle video, offline. Nothing is posted. Close the window to stop; run it again to carry on.
cd /d "%~dp0"
".venv\Scripts\python.exe" make_all.py %*
echo.
echo Finished. The list is in build\all\REPORT.txt
pause
