import sqlite3
from datetime import datetime
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Crea un respaldo coherente de SQLite sin copiar un archivo en uso.'
    def handle(self, *args, **options):
        folder = settings.BASE_DIR / 'backups'
        folder.mkdir(exist_ok=True)
        path = folder / ('novaservicios-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.sqlite3')
        with sqlite3.connect(settings.DATABASES['default']['NAME']) as source, sqlite3.connect(path) as dest:
            source.backup(dest)
        self.stdout.write(str(path))
