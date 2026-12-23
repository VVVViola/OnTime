@echo off
setlocal
cd /d "%~dp0"
echo Start Docker Desktop first. Checking the OnTime containers...
echo The final check uses Gemini and saves one sample request.
set "shell=pwsh.exe"
where pwsh.exe >nul 2>&1 || set "shell=powershell.exe"
"%shell%" -NoProfile -File "%~dp0verify-docker.ps1"
if errorlevel 1 (
  echo Verification did not finish. Review the error above.
  echo If only the agent failed, run .\verify-docker.ps1 -SkipBuild in PowerShell 7.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:15173/
echo Containers will stay running until you use stop-docker.cmd.
pause
