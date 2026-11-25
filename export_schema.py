"""Exporta el diccionario técnico sin datos ni secretos de las cuentas."""
import os
import json
from pathlib import Path
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.apps import apps

schema = []
for model in apps.get_app_config('gestion').get_models():
    fields = []
    for f in model._meta.fields:
        detail = []
        if f.primary_key: detail.append('PK automática')
        if f.unique and not f.primary_key: detail.append('Único')
        if f.max_length: detail.append(f'Máximo {f.max_length} caracteres')
        if getattr(f, 'max_digits', None): detail.append(f'{f.max_digits} dígitos / {f.decimal_places} decimales')
        if f.is_relation:
            detail.append(f'FK → {f.related_model._meta.db_table}; {f.remote_field.on_delete.__name__}')
        if f.choices: detail.append('Opciones: ' + ', '.join(str(a) for a, _ in f.choices))
        for v in f.validators:
            if hasattr(v, 'limit_value') and type(v).__name__ in ('MinValueValidator', 'MaxValueValidator'):
                detail.append(f'{type(v).__name__}: {v.limit_value}')
        fields.append([f.column, f.get_internal_type(), 'Sí' if f.null else 'No', '; '.join(detail) or '—'])
    schema.append({'model': model.__name__, 'table': model._meta.db_table, 'fields': fields,
                   'constraints': [str(c) for c in model._meta.constraints]})
Path('docs/diccionario.json').write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding='utf-8')
print('Diccionario exportado sin registros de usuarios.')
