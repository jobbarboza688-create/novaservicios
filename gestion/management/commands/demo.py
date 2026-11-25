import json
import secrets
from datetime import date
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import transaction
from gestion.models import Area, Perfil, Plan, Objetivo, Indicador, Meta, Medicion, Proyecto, Actividad, Recurso, Asignacion
from gestion.access import audit

class Command(BaseCommand):
    help = 'Carga datos ficticios y genera credenciales aleatorias una sola vez.'
    def add_arguments(self, parser):
        parser.add_argument('--credentials-file', default='privado/credenciales.json')
    @transaction.atomic
    def handle(self, *args, **options):
        if get_user_model().objects.exists():
            raise CommandError('La base ya contiene usuarios. No se modificó ninguna cuenta.')
        target = Path(options['credentials_file'])
        if target.exists():
            raise CommandError('El archivo de credenciales ya existe. No se sobrescribirá.')
        areas = [Area.objects.create(nombre=n) for n in ['Operaciones', 'Comercial']]
        accounts = []
        users = []
        for username, name, r, a in [('admin', 'Administración NovaServicios', 'administrador', None), ('responsable', 'Laura Méndez', 'responsable', areas[0]), ('colaborador', 'Diego Rojas', 'colaborador', areas[0]), ('comercial', 'Ana Solís', 'responsable', areas[1])]:
            password = secrets.token_urlsafe(18)
            user = get_user_model().objects.create_user(username=username, password=password, first_name=name, is_staff=r == 'administrador', is_superuser=r == 'administrador')
            Perfil.objects.create(usuario=user, rol=r, area=a)
            users.append(user)
            accounts.append({'usuario': username, 'nombre': name, 'rol': r, 'area': str(a) if a else 'Todas', 'password': password})
        areas[0].responsable, areas[1].responsable = users[1], users[3]
        for a in areas:
            a.save()
        plan = Plan.objects.create(nombre='Plan estratégico 2026', inicio=date(2026, 1, 1), fin=date(2026, 12, 31), descripcion='Mejorar la experiencia del cliente y fortalecer la eficiencia de NovaServicios.')
        for index, (a, title, project, indicator, unit, sense, target_value, reading) in enumerate([
            (areas[0], 'Mejorar la satisfacción del cliente', 'Atención digital', 'Satisfacción del cliente', '%', 'aumentar', 90, 92),
            (areas[0], 'Reducir tiempos de atención', 'Optimización del soporte', 'Tiempo medio de respuesta', 'horas', 'reducir', 4, 6),
            (areas[1], 'Ampliar la cartera de clientes', 'Campaña comercial', 'Clientes nuevos', 'clientes', 'aumentar', 30, 22),
        ]):
            owner = users[1] if a == areas[0] else users[3]
            worker = users[2] if a == areas[0] else users[3]
            objective = Objetivo.objects.create(nombre=title, plan=plan, area=a, descripcion='Objetivo del caso ficticio de demostración.')
            indicator_obj = Indicador.objects.create(nombre=indicator, objetivo=objective, unidad=unit, sentido=sense, frecuencia='mensual', formula=['Respuestas positivas / respuestas totales × 100', 'Total de horas de respuesta / solicitudes atendidas', 'Conteo de clientes nuevos del mes'][index])
            Meta.objects.create(indicador=indicator_obj, fecha=date(2026, 11, 1), valor=target_value)
            Medicion.objects.create(indicador=indicator_obj, fecha=date(2026, 11, 15), valor=reading, observaciones='Datos ficticios para demostración.')
            project_obj = Proyecto.objects.create(nombre=project, objetivo=objective, responsable=owner, inicio=date(2026, 1, 1), fin=date(2026, 12, 31), presupuesto=[1500000, 800000, 600000][index])
            for j, title_task in enumerate(['Diagnóstico inicial', 'Implementación', 'Evaluación de resultados']):
                Actividad.objects.create(nombre=title_task, proyecto=project_obj, responsable=worker, inicio=date(2026, 2 + j * 3, 1), fin=date(2026, 4 + j * 3, 28), avance=[[100, 75, 30], [100, 40, 0], [100, 60, 20]][index][j])
            resource = Recurso.objects.create(nombre='Horas de equipo — ' + project, tipo='humano', unidad='horas')
            Asignacion.objects.create(proyecto=project_obj, recurso=resource, cantidad=80)
        audit(users[0], 'cargar_demostracion', reference='Datos ficticios iniciales')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x', encoding='utf-8') as stream:
            json.dump(accounts, stream, ensure_ascii=False, indent=2)
        self.stdout.write(self.style.SUCCESS('Datos de demostración creados. Credenciales guardadas en archivo privado; no se muestran en consola.'))
