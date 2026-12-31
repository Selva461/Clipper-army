@echo off
rem My Channels, the v2 channel screen (this laptop only). server.py opens the page, and starts the screen first if it is not running yet.
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0v2\dashboard\server.py"
