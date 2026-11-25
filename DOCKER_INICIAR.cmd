@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" preparar_docker.py
if errorlevel 1 goto fin
docker compose up -d --build web
if errorlevel 1 goto fin
start "" "http://127.0.0.1:8766/"
:fin
pause
