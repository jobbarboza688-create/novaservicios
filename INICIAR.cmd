@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Primero ejecuta INSTALAR.cmd
  pause
  exit /b 1
)
echo NovaServicios se abre en http://127.0.0.1:8765/
echo Conserva esta ventana abierta mientras usas el sistema.
start "" "http://127.0.0.1:8765/"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8765 --noreload
pause
