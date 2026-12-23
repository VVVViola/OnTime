@echo off
setlocal
cd /d "%~dp0"
docker compose -p ontimecheck stop
pause
