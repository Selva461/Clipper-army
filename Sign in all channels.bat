@echo off
rem One-time sign-ins: YouTube (posting) and Google Drive (backup) for every channel. Each opens a Google page:
rem pick the channel's own Google account and press Allow. Nothing here types or stores a password.
cd /d "%~dp0v2"
for %%C in (story story_b chatclipit emperors) do (
  echo.
  echo === %%C : YouTube ===
  "%~dp0.venv\Scripts\python.exe" -m factory login %%C
  echo === %%C : Google Drive ===
  "%~dp0.venv\Scripts\python.exe" -m factory drive-login %%C
)
echo.
echo All done. You can close this window.
pause
