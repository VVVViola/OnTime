@echo off
setlocal
cd /d "%~dp0"
set "ONTIME_WEB_PORT=15173"
set "ONTIME_API_PORT=18000"
docker compose -p ontimecheck up -d --build backend || goto failed
rem Refresh the upstream address cached by the running nginx container.
docker compose -p ontimecheck restart frontend || goto failed
powershell.exe -NoProfile -Command "for ($i=0; $i -lt 45; $i++) {try {$r=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:18000/ -TimeoutSec 3; if ($r.Content -match 'Swagger UI' -and (Invoke-RestMethod http://127.0.0.1:15173/api/health -TimeoutSec 3).status -eq 'ok') {exit 0}} catch {}; Start-Sleep 2}; exit 1"
if errorlevel 1 goto failed
echo PASS: Swagger and frontend API connection verified.
start "" "http://127.0.0.1:18000/"
exit /b 0
:failed
echo Update or verification failed. Check docker compose -p ontimecheck ps
pause
exit /b 1
