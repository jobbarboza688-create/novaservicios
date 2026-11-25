"""Ejecutar con el Python del entorno virtual para registrar evidencia reproducible."""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

base = Path(__file__).resolve().parent
out = base / 'docs' / 'evidencias'
out.mkdir(parents=True, exist_ok=True)
results = []
for args in [['check'], ['makemigrations', '--check', '--dry-run'], ['test', '--verbosity', '2']]:
    proc = subprocess.run([sys.executable, 'manage.py', *args], cwd=base, capture_output=True, text=True, encoding='utf-8', errors='replace')
    text = proc.stdout + '\n' + proc.stderr
    (out / (args[0] + '.txt')).write_text(text, encoding='utf-8')
    results.append({'command': 'manage.py ' + ' '.join(args), 'exit_code': proc.returncode})
    if args[0] == 'test':
        count = re.search(r'Ran (\d+) tests', text)
        tests = re.findall(r'(test_\w+) \(gestion.tests.SistemaTests\.test_\w+\)', text)
        summary = {'fecha': datetime.now(ZoneInfo('America/Costa_Rica')).isoformat(), 'total': int(count.group(1)) if count else None, 'resultado': 'APROBADO' if proc.returncode == 0 else 'FALLIDO', 'casos': tests, 'comprobaciones': results}
        (out / 'resultados.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(args[0], 'OK' if proc.returncode == 0 else 'ERROR')
sys.exit(0 if all(r['exit_code'] == 0 for r in results) else 1)
