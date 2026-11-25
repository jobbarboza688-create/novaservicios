@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" manage.py test --verbosity 2
pause
