@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py migrate
if errorlevel 1 goto error
echo Instalacion finalizada. Si es una copia nueva sin datos, consulta README.md.
pause
exit /b 0
:error
echo No se pudo completar la instalacion. Revisa el mensaje anterior.
pause
exit /b 1
