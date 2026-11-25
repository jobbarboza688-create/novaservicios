"""Prepara datos privados y fuente CI; nunca sobrescribe una base Docker existente."""
from pathlib import Path
import secrets
import sqlite3
import subprocess
import tarfile

root = Path(__file__).resolve().parent
data = root / 'docker-data'
data.mkdir(exist_ok=True)
if not (data / 'db.sqlite3').exists():
    if not (root / 'db.sqlite3').exists():
        raise SystemExit('Primero prepara la aplicación local con INSTALAR.cmd y manage.py demo.')
    with sqlite3.connect(root / 'db.sqlite3') as source, sqlite3.connect(data / 'db.sqlite3') as dest:
        source.backup(dest)
    (data / '.local-secret').write_text((root / '.local-secret').read_text())
private = root / 'privado'
private.mkdir(exist_ok=True)
password = private / 'jenkins_password.txt'
if not password.exists():
    password.write_text(secrets.token_urlsafe(24), encoding='utf-8')
archive = root / '.ci-source.tar'
subprocess.run(['git', 'archive', '--format=tar', '-o', str(archive), 'HEAD'], cwd=root, check=True)
target = root / 'ci-source'
target.mkdir(exist_ok=True)
with tarfile.open(archive) as stream:
    stream.extractall(target, filter='data')
print('Datos Docker preservados y fuente CI preparada. Contraseña Jenkins guardada en privado.')
