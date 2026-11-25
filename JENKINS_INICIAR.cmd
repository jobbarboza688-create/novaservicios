@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" preparar_docker.py
if errorlevel 1 goto fin
docker compose --profile ci up -d --build jenkins
if errorlevel 1 goto fin
echo Jenkins puede tardar un minuto en iniciar.
start "" "http://127.0.0.1:8081/"
:fin
pause
