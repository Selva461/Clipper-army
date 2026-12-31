@echo off
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" (".venv\Scripts\python.exe" -m clipper app) else (python -m clipper app)
pause
