from datetime import date
import time
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, Client
from django_otp.oath import totp
from django_otp.plugins.otp_totp.models import TOTPDevice
from .models import Area, Plan, Objetivo, Proyecto, Actividad, Perfil, Bitacora, Indicador, Meta, Medicion, CodigoRecuperacion, Recurso, Asignacion
from .auth_views import digest

class SistemaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('admin', password='Pruebas-Solo-8347!')
        cls.area = Area.objects.create(nombre='Operaciones')
        cls.other_area = Area.objects.create(nombre='Comercial')
        cls.manager = get_user_model().objects.create_user('responsable', password='Pruebas-Solo-8347!')
        cls.worker = get_user_model().objects.create_user('colaborador', password='Pruebas-Solo-8347!')
        Perfil.objects.create(usuario=cls.manager, rol='responsable', area=cls.area)
        Perfil.objects.create(usuario=cls.worker, rol='colaborador', area=cls.area)
        cls.plan = Plan.objects.create(nombre='Plan 2026', inicio=date(2026, 1, 1), fin=date(2026, 12, 31))
        cls.objective = Objetivo.objects.create(nombre='Mejorar atención', plan=cls.plan, area=cls.area)
        cls.other_objective = Objetivo.objects.create(nombre='Crecer ventas', plan=cls.plan, area=cls.other_area)
        cls.project = Proyecto.objects.create(nombre='Atención digital', objetivo=cls.objective, responsable=cls.manager, inicio=date(2026, 1, 1), fin=date(2026, 12, 31))
        cls.other_project = Proyecto.objects.create(nombre='Proyecto reservado comercial', objetivo=cls.other_objective, responsable=cls.admin, inicio=date(2026, 1, 1), fin=date(2026, 12, 31))
        cls.activity = Actividad.objects.create(nombre='Implementar', proyecto=cls.project, responsable=cls.worker, inicio=date(2026, 2, 1), fin=date(2026, 3, 1), avance=25)
        cls.other_activity = Actividad.objects.create(nombre='Actividad ajena', proyecto=cls.project, responsable=cls.manager, inicio=date(2026, 2, 1), fin=date(2026, 3, 1))
        cls.indicator = Indicador.objects.create(nombre='Satisfacción', objetivo=cls.objective, unidad='%', formula='positivas/total*100', frecuencia='mensual', sentido='aumentar')
        Meta.objects.create(indicador=cls.indicator, fecha=date(2026, 3, 1), valor=90)
        Medicion.objects.create(indicador=cls.indicator, fecha=date(2026, 3, 2), valor=92)

    def verified(self, user):
        self.client.force_login(user)
        device = TOTPDevice.objects.create(user=user, name='Test', confirmed=True)
        session = self.client.session
        session['otp_device_id'] = device.persistent_id
        session.save()
        return device

    def test_anonymous_redirect(self):
        self.assertRedirects(self.client.get('/'), '/ingresar/')

    def test_password_alone_cannot_access(self):
        self.client.force_login(self.admin)
        for path in ['/', '/usuarios/', '/admin/', '/reportes/', '/bitacora/']:
            self.assertEqual(self.client.get(path).status_code, 302)

    def test_password_starts_enrollment(self):
        self.assertRedirects(self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'}), '/verificar/')
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertContains(self.client.get('/verificar/'), 'Configura tu autenticador')

    def test_totp_enrollment_and_replay(self):
        self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'})
        device = TOTPDevice.objects.get(user=self.admin)
        code = str(totp(device.bin_key, step=device.step, t0=device.t0, digits=device.digits)).zfill(6)
        self.assertRedirects(self.client.post('/verificar/', {'codigo': code}), '/recuperacion/')
        self.assertEqual(CodigoRecuperacion.objects.filter(usuario=self.admin).count(), 8)
        self.assertEqual(self.client.get('/').status_code, 200)
        self.client.post('/salir/')
        self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'})
        self.assertContains(self.client.post('/verificar/', {'codigo': code}), 'Código inválido')

    def test_invalid_otp_stays_out(self):
        self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'})
        self.client.post('/verificar/', {'codigo': 'invalid'})
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_recovery_consumed_once(self):
        TOTPDevice.objects.create(user=self.admin, confirmed=True)
        recovery = CodigoRecuperacion.objects.create(usuario=self.admin, digest=digest('aabbccddeeff0011'))
        self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'})
        self.assertRedirects(self.client.post('/verificar/', {'codigo': 'aabbccddeeff0011'}), '/')
        recovery.refresh_from_db()
        self.assertTrue(recovery.usado)
        self.client.post('/salir/')
        self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'})
        self.assertContains(self.client.post('/verificar/', {'codigo': 'aabbccddeeff0011'}), 'Código inválido')

    def test_login_rate_limit(self):
        for _ in range(5):
            self.client.post('/ingresar/', {'username': 'admin', 'password': 'bad'})
        self.assertContains(self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'}), 'Demasiados intentos')

    def test_expired_pending_session(self):
        self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'})
        session = self.client.session
        session['pending_since'] = time.time() - 400
        session.save()
        self.assertRedirects(self.client.get('/verificar/'), '/ingresar/')

    def test_csrf_required(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post('/ingresar/', {'username': 'admin'}).status_code, 403)

    def test_admin_views_all_modules(self):
        self.verified(self.admin)
        for key in ['areas', 'planes', 'objetivos', 'indicadores', 'metas', 'mediciones', 'proyectos', 'actividades', 'recursos', 'asignaciones']:
            self.assertEqual(self.client.get(f'/gestion/{key}/').status_code, 200)
            self.assertEqual(self.client.get(f'/gestion/{key}/crear/').status_code, 200)
        self.assertContains(self.client.get('/'), 'Resumen estratégico')

    def test_manager_area_isolation(self):
        self.verified(self.manager)
        response = self.client.get('/gestion/proyectos/')
        self.assertContains(response, 'Atención digital')
        self.assertNotContains(response, 'Proyecto reservado comercial')
        self.assertEqual(self.client.get(f'/gestion/proyectos/{self.other_project.pk}/editar/').status_code, 404)

    def test_manager_cannot_admin_users(self):
        self.verified(self.manager)
        for path in ['/usuarios/', '/bitacora/', '/admin/', '/gestion/areas/crear/', '/gestion/planes/crear/']:
            self.assertEqual(self.client.get(path).status_code, 403)

    def test_worker_only_assigned_activities(self):
        self.verified(self.worker)
        self.assertNotContains(self.client.get('/gestion/actividades/'), 'Actividad ajena')
        self.assertEqual(self.client.get(f'/gestion/actividades/{self.other_activity.pk}/editar/').status_code, 404)

    def test_worker_only_progress(self):
        self.verified(self.worker)
        self.client.post(f'/gestion/actividades/{self.activity.pk}/editar/', {'avance': 50, 'nombre': 'Manipulado', 'responsable': self.admin.pk})
        self.activity.refresh_from_db()
        self.assertEqual(self.activity.avance, 50)
        self.assertEqual(self.activity.nombre, 'Implementar')
        self.assertEqual(self.activity.responsable, self.worker)

    def test_worker_cannot_create_delete(self):
        self.verified(self.worker)
        self.assertEqual(self.client.post('/gestion/actividades/crear/', {}).status_code, 403)
        self.assertEqual(self.client.post(f'/gestion/actividades/{self.activity.pk}/eliminar/').status_code, 403)

    def test_foreign_key_tampering(self):
        self.verified(self.manager)
        response = self.client.post('/gestion/proyectos/crear/', {'nombre': 'Ataque', 'objetivo': self.other_objective.pk, 'responsable': self.manager.pk, 'inicio': '2026-01-01', 'fin': '2026-12-31', 'presupuesto': 0})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Proyecto.objects.filter(nombre='Ataque').exists())

    def test_create_audited(self):
        self.verified(self.admin)
        self.assertEqual(self.client.post('/gestion/areas/crear/', {'nombre': 'Finanzas', 'responsable': ''}).status_code, 302)
        self.assertTrue(Bitacora.objects.filter(accion='crear', referencia='Finanzas').exists())

    def test_protected_delete(self):
        self.verified(self.admin)
        self.client.post(f'/gestion/areas/{self.area.pk}/eliminar/')
        self.assertTrue(Area.objects.filter(pk=self.area.pk).exists())
        self.assertFalse(Bitacora.objects.filter(accion='eliminar', referencia='Operaciones').exists())

    def test_date_validation(self):
        self.plan.fin = date(2025, 1, 1)
        with self.assertRaises(ValidationError):
            self.plan.full_clean()

    def test_progress_validation(self):
        self.activity.avance = 101
        with self.assertRaises(ValidationError):
            self.activity.full_clean()

    def test_activity_period(self):
        self.activity.inicio = date(2025, 1, 1)
        with self.assertRaises(ValidationError):
            self.activity.full_clean()

    def test_project_period(self):
        self.project.fin = date(2027, 1, 1)
        with self.assertRaises(ValidationError):
            self.project.full_clean()

    def test_plan_cannot_exclude_existing_projects(self):
        self.plan.fin = date(2026, 6, 1)
        with self.assertRaises(ValidationError):
            self.plan.full_clean()

    def test_objective_cannot_move_to_short_plan(self):
        short = Plan.objects.create(nombre='Plan corto', inicio=date(2026, 6, 1), fin=date(2026, 9, 1))
        self.objective.plan = short
        with self.assertRaises(ValidationError):
            self.objective.full_clean()

    def test_report_indicator(self):
        self.verified(self.admin)
        self.assertEqual(self.client.get('/reportes/?hasta=2026-12-31').context['indicator_rows'][0]['estado'], 'Cumplida')

    def test_reduction_indicator(self):
        self.indicator.sentido = 'reducir'
        self.indicator.save()
        self.verified(self.admin)
        self.assertEqual(self.client.get('/reportes/?hasta=2026-12-31').context['indicator_rows'][0]['estado'], 'En seguimiento')

    def test_stale_measurement(self):
        Meta.objects.create(indicador=self.indicator, fecha=date(2026, 4, 1), valor=95)
        self.verified(self.admin)
        self.assertEqual(self.client.get('/reportes/?hasta=2026-12-31').context['indicator_rows'][0]['estado'], 'Pendiente de medición')

    def test_zero_target(self):
        Meta.objects.filter(indicador=self.indicator).update(valor=0)
        self.verified(self.admin)
        self.assertIsNone(self.client.get('/reportes/?hasta=2026-12-31').context['indicator_rows'][0]['porcentaje'])

    def test_export_is_scoped(self):
        self.verified(self.manager)
        response = self.client.get('/reportes/?formato=csv&hasta=2026-12-31')
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertNotIn('Proyecto reservado comercial', response.content.decode())
        self.assertTrue(Bitacora.objects.filter(accion='exportar_reporte').exists())

    def test_csv_injection_neutralized(self):
        self.project.nombre = '=SUM(1,2)'
        self.project.save()
        self.verified(self.admin)
        self.assertIn("'=SUM(1,2)", self.client.get('/reportes/?formato=csv&hasta=2026-12-31').content.decode())

    def test_invalid_filters_no_crash(self):
        self.verified(self.admin)
        for query in ['hasta=invalid', 'area=abc', 'desde=2027-01-01&hasta=2026-01-01']:
            self.assertContains(self.client.get('/reportes/?' + query), 'Revisa el área')

    def test_inactive_account(self):
        self.admin.is_active = False
        self.admin.save()
        self.client.post('/ingresar/', {'username': 'admin', 'password': 'Pruebas-Solo-8347!'})
        self.assertNotIn('pending_user', self.client.session)

    def test_user_creation_hashed_password(self):
        self.verified(self.admin)
        response = self.client.post('/usuarios/crear/', {'username': 'nuevo', 'first_name': 'Nuevo', 'last_name': '', 'email': '', 'is_active': 'on', 'rol': 'colaborador', 'area': self.area.pk, 'nueva_clave': 'Aleatoria-Segura-1248!'})
        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(username='nuevo')
        self.assertTrue(user.check_password('Aleatoria-Segura-1248!'))
        self.assertNotEqual(user.password, 'Aleatoria-Segura-1248!')
        self.assertEqual(user.perfil.rol, 'colaborador')

    def test_logout_is_post(self):
        self.verified(self.admin)
        self.assertEqual(self.client.get('/salir/').status_code, 405)
        self.client.post('/salir/')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_session_invalidated_by_2fa_reset(self):
        device = self.verified(self.admin)
        device.delete()
        self.assertEqual(self.client.get('/').status_code, 302)

    def test_area_tampered_report(self):
        self.verified(self.manager)
        response = self.client.get(f'/reportes/?area={self.other_area.pk}')
        self.assertNotContains(response, 'Proyecto reservado comercial')
        self.assertEqual(response.context['projects'], [])

    def test_full_planning_workflow(self):
        self.verified(self.admin)
        def create(key, values):
            response = self.client.post(f'/gestion/{key}/crear/', values)
            self.assertEqual(response.status_code, 302, key)
        create('areas', {'nombre': 'Calidad'})
        area = Area.objects.get(nombre='Calidad')
        create('planes', {'nombre': 'Plan integrado', 'inicio': '2026-01-01', 'fin': '2026-12-31'})
        plan = Plan.objects.get(nombre='Plan integrado')
        create('objetivos', {'nombre': 'Mejorar calidad', 'plan': plan.pk, 'area': area.pk})
        objective = Objetivo.objects.get(nombre='Mejorar calidad')
        create('indicadores', {'nombre': 'Calidad medida', 'objetivo': objective.pk, 'unidad': '%', 'formula': 'Conformes / total × 100', 'frecuencia': 'mensual', 'sentido': 'aumentar'})
        indicator = Indicador.objects.get(nombre='Calidad medida')
        create('metas', {'indicador': indicator.pk, 'fecha': '2026-10-01', 'valor': 95})
        create('mediciones', {'indicador': indicator.pk, 'fecha': '2026-10-15', 'valor': 98})
        create('proyectos', {'nombre': 'Calidad integrada', 'objetivo': objective.pk, 'responsable': self.admin.pk, 'inicio': '2026-02-01', 'fin': '2026-12-01', 'presupuesto': 1000})
        project = Proyecto.objects.get(nombre='Calidad integrada')
        create('actividades', {'nombre': 'Revisar proceso', 'proyecto': project.pk, 'responsable': self.admin.pk, 'inicio': '2026-03-01', 'fin': '2026-10-01', 'avance': 100})
        create('recursos', {'nombre': 'Equipo', 'tipo': 'humano', 'unidad': 'horas'})
        resource = Recurso.objects.get(nombre='Equipo')
        create('asignaciones', {'proyecto': project.pk, 'recurso': resource.pk, 'cantidad': 10})
        report = self.client.get(f'/reportes/?proyecto={project.pk}&hasta=2026-12-31')
        self.assertEqual(report.context['projects'][0]['avance'], 100)
        self.assertEqual(report.context['indicator_rows'][0]['estado'], 'Cumplida')
        self.assertEqual(Bitacora.objects.filter(accion='crear').count(), 10)

    def test_duplicate_target_rejected(self):
        self.verified(self.admin)
        self.client.post('/gestion/metas/crear/', {'indicador': self.indicator.pk, 'fecha': '2026-03-01', 'valor': 99})
        self.assertEqual(Meta.objects.filter(indicador=self.indicator).count(), 1)

    def test_resource_quantity_positive(self):
        r = Recurso.objects.create(nombre='Horas', tipo='humano', unidad='h')
        assignment = Asignacion(proyecto=self.project, recurso=r, cantidad=0)
        with self.assertRaises(ValidationError):
            assignment.full_clean()

    def test_negative_budget_rejected(self):
        self.project.presupuesto = -1
        with self.assertRaises(ValidationError):
            self.project.full_clean()

    def test_account_without_role_denied(self):
        u = get_user_model().objects.create_user('sinrol', password='Aleatoria-Segura-1248!')
        self.verified(u)
        self.assertEqual(self.client.get('/').status_code, 403)

    def test_self_deactivation_rejected(self):
        self.verified(self.admin)
        self.client.post(f'/usuarios/{self.admin.pk}/editar/', {'username': 'admin', 'rol': 'administrador', 'area': ''})
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
    # QuickChart: every external call is replaced by unittest.mock.
    def quickchart_response(self, mocked):
        import base64
        from email.message import Message
        response = mocked.return_value.__enter__.return_value
        response.status = 200
        response.headers = Message()
        response.headers['Content-Type'] = 'image/png'
        response.read.return_value = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aWZkAAAAASUVORK5CYII=')
        return response

    def test_quickchart_success(self):
        import json
        from unittest.mock import patch
        self.verified(self.admin)
        with patch('gestion.quickchart.urlopen') as remote:
            self.quickchart_response(remote)
            response = self.client.get('/reportes/', {'grafico': 'quickchart', 'hasta': '2026-12-31'})
            self.assertContains(response, 'data:image/png;base64,')
            self.assertContains(response, 'project-chart')
            request = remote.call_args.args[0]
            self.assertEqual(request.full_url, 'https://quickchart.io/chart')
            self.assertEqual(request.get_method(), 'POST')
            self.assertEqual(remote.call_args.kwargs['timeout'], 5)
            payload = json.loads(request.data)
            self.assertEqual(payload['chart']['type'], 'bar')
            self.assertEqual(payload['chart']['data']['labels'], ['Proyecto 1', 'Proyecto 2'])
            self.assertEqual(payload['chart']['data']['datasets'][0]['data'], [12.5, 0])
            self.assertNotIn(self.project.nombre, request.data.decode())
            self.assertNotIn('Pruebas-Solo', request.data.decode())
        self.assertTrue(Bitacora.objects.filter(usuario=self.admin, accion='consultar_quickchart').exists())

    def test_quickchart_timeout(self):
        from unittest.mock import patch
        self.verified(self.admin)
        with patch('gestion.quickchart.urlopen', side_effect=TimeoutError):
            response = self.client.get('/reportes/?grafico=quickchart&hasta=2026-12-31')
        self.assertContains(response, 'QuickChart no está disponible')
        self.assertContains(response, 'project-chart')
        self.assertContains(response, 'chart.umd.js')
        self.assertTrue(Bitacora.objects.filter(accion='consultar_quickchart').exists())

    def test_quickchart_invalid_response(self):
        from unittest.mock import patch
        from .quickchart import MAX_BYTES
        self.verified(self.admin)
        for kind in ['html', 'truncated', 'oversized', 'status']:
            with self.subTest(kind=kind), patch('gestion.quickchart.urlopen') as remote:
                reply = self.quickchart_response(remote)
                if kind == 'html':
                    reply.headers.replace_header('Content-Type', 'text/html')
                elif kind == 'truncated':
                    reply.read.return_value = b'not a PNG'
                elif kind == 'oversized':
                    reply.read.return_value = b'x' * (MAX_BYTES + 1)
                else:
                    reply.status = 503
                response = self.client.get('/reportes/?grafico=quickchart&hasta=2026-12-31')
                self.assertContains(response, 'QuickChart no está disponible')
                self.assertNotContains(response, 'data:image/png;base64,')
                self.assertContains(response, 'project-chart')

    def test_quickchart_worker_scope(self):
        import json
        from unittest.mock import patch
        self.verified(self.worker)
        with patch('gestion.quickchart.urlopen') as remote:
            self.quickchart_response(remote)
            response = self.client.get('/reportes/?grafico=quickchart&hasta=2026-12-31')
            self.assertContains(response, self.project.nombre)
            self.assertNotContains(response, self.other_project.nombre)
            payload = json.loads(remote.call_args.args[0].data)
            self.assertEqual(payload['chart']['data']['labels'], ['Proyecto 1'])
            self.assertEqual(payload['chart']['data']['datasets'][0]['data'], [25])

    def test_quickchart_invalid_filter_and_empty(self):
        from unittest.mock import patch
        self.verified(self.worker)
        with patch('gestion.quickchart.urlopen') as remote:
            response = self.client.get('/reportes/', {'grafico': 'quickchart', 'area': self.other_area.pk})
            self.assertContains(response, 'Revisa el área')
            response = self.client.get('/reportes/?grafico=quickchart&hasta=2020-01-01')
            self.assertContains(response, 'Sin proyectos')
            remote.assert_not_called()

    def test_quickchart_requires_2fa(self):
        from unittest.mock import patch
        with patch('gestion.quickchart.urlopen') as remote:
            self.assertRedirects(self.client.get('/reportes/?grafico=quickchart'), '/ingresar/')
            self.client.force_login(self.worker)
            self.assertRedirects(self.client.get('/reportes/?grafico=quickchart'), '/ingresar/')
            remote.assert_not_called()
        self.assertFalse(Bitacora.objects.filter(accion='consultar_quickchart').exists())

    def test_quickchart_is_explicit(self):
        from unittest.mock import patch
        self.verified(self.admin)
        with patch('gestion.quickchart.urlopen') as remote:
            self.assertEqual(self.client.get('/').status_code, 200)
            self.assertContains(self.client.get('/reportes/'), 'project-chart')
            self.assertEqual(self.client.get('/reportes/?formato=csv&grafico=quickchart').status_code, 200)
            remote.assert_not_called()

    def test_quickchart_network_error_and_disabled(self):
        from unittest.mock import patch
        from urllib.error import URLError
        self.verified(self.admin)
        with patch('gestion.quickchart.urlopen', side_effect=URLError('offline')):
            self.assertContains(self.client.get('/reportes/?grafico=quickchart&hasta=2026-12-31'), 'QuickChart no está disponible')
        with self.settings(QUICKCHART_ENABLED=False), patch('gestion.quickchart.urlopen') as remote:
            self.assertContains(self.client.get('/reportes/?grafico=quickchart&hasta=2026-12-31'), 'QuickChart no está disponible')
            remote.assert_not_called()
