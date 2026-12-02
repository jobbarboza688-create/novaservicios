import csv
from datetime import date
from decimal import Decimal
from django.conf import settings
from .quickchart import bar_chart
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Q, ProtectedError
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters
from .access import MODULES, role, scoped, can_write, audit
from .forms import record_form, UsuarioForm
from .models import Area, Proyecto, Actividad, Indicador, Meta, Medicion, Perfil, Bitacora

def config(key):
    if key not in MODULES:
        raise Http404
    return MODULES[key]

def display(obj, field):
    value = getattr(obj, f'get_{field}_display', lambda: getattr(obj, field))()
    if value is None:
        return '—'
    if isinstance(value, date):
        return value.strftime('%d/%m/%Y')
    return str(value)

def listado(request, key):
    model, title, columns = config(key)
    qs = scoped(model, request.user).order_by('-pk')
    search = request.GET.get('q', '').strip()[:100]
    if search:
        if any(f.name == 'nombre' for f in model._meta.fields):
            qs = qs.filter(nombre__icontains=search)
        elif any(f.name == 'indicador' for f in model._meta.fields):
            qs = qs.filter(indicador__nombre__icontains=search)
        else:
            qs = qs.filter(proyecto__nombre__icontains=search)
    page = Paginator(qs, 15).get_page(request.GET.get('page'))
    rows = [{'id': obj.pk, 'values': [display(obj, col) for col in columns]} for obj in page]
    return render(request, 'list.html', {'title': title, 'key': key, 'headers': [model._meta.get_field(c).verbose_name.capitalize() for c in columns], 'rows': rows, 'page': page, 'q': search, 'create': can_write(request.user, key, 'create'), 'edit': can_write(request.user, key), 'delete': can_write(request.user, key, 'delete')})

def editar(request, key, pk=None):
    model, title, _ = config(key)
    if not can_write(request.user, key, 'edit' if pk else 'create'):
        raise PermissionDenied
    obj = get_object_or_404(scoped(model, request.user), pk=pk) if pk else None
    form = record_form(model, request.user, request.POST or None, obj)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            saved = form.save()
            audit(request.user, 'editar' if pk else 'crear', saved)
        messages.success(request, 'Registro guardado.')
        return redirect('listado', key=key)
    return render(request, 'form.html', {'title': ('Editar ' if pk else 'Crear ') + title.lower(), 'form': form, 'back': f'/gestion/{key}/'})

def eliminar(request, key, pk):
    model, title, _ = config(key)
    if not can_write(request.user, key, 'delete'):
        raise PermissionDenied
    obj = get_object_or_404(scoped(model, request.user), pk=pk)
    if request.method == 'POST':
        try:
            with transaction.atomic():
                audit(request.user, 'eliminar', obj)
                obj.delete()
            messages.success(request, 'Registro eliminado.')
        except ProtectedError:
            messages.error(request, 'No se puede eliminar: tiene registros relacionados. Revisa sus dependencias.')
        return redirect('listado', key=key)
    return render(request, 'delete.html', {'obj': obj, 'title': 'Eliminar registro', 'back': f'/gestion/{key}/'})

def report_data(request):
    projects = scoped(Proyecto, request.user)
    indicators = scoped(Indicador, request.user)
    areas = scoped(Area, request.user)
    area, project = request.GET.get('area', ''), request.GET.get('proyecto', '')
    start_text, end_text = request.GET.get('desde', ''), request.GET.get('hasta', '')
    try:
        start = date.fromisoformat(start_text) if start_text else None
        end = date.fromisoformat(end_text) if end_text else timezone.localdate()
        if start and start > end:
            raise ValueError
        if area:
            area_pk = int(area)
            if not areas.filter(pk=area_pk).exists():
                raise ValueError
            projects = projects.filter(objetivo__area_id=area_pk)
            indicators = indicators.filter(objetivo__area_id=area_pk)
        if project:
            project_pk = int(project)
            if not projects.filter(pk=project_pk).exists():
                raise ValueError
            projects = projects.filter(pk=project_pk)
            indicators = indicators.filter(objetivo_id__in=projects.values('objetivo_id'))
    except (ValueError, TypeError):
        return {'error': 'Revisa el área, proyecto y período seleccionados.', 'projects': [], 'indicator_rows': [], 'areas': areas, 'project_options': scoped(Proyecto, request.user), 'activities': scoped(Actividad, request.user).none(), 'chart': {'labels': [], 'values': []}}
    if start:
        projects = projects.filter(fin__gte=start)
    projects = projects.filter(inicio__lte=end)
    activities = scoped(Actividad, request.user).filter(proyecto__in=projects, inicio__lte=end)
    if start:
        activities = activities.filter(fin__gte=start)
    project_rows = []
    for p in projects.select_related('objetivo__area', 'responsable').order_by('nombre'):
        av = activities.filter(proyecto=p).aggregate(v=Avg('avance'))['v']
        project_rows.append({'obj': p, 'avance': round(av, 1) if av is not None else 0, 'sin_actividades': av is None})
    indicator_rows = []
    for indicator in indicators.select_related('objetivo__area').order_by('nombre'):
        targets = Meta.objects.filter(indicador=indicator, fecha__lte=end)
        readings = Medicion.objects.filter(indicador=indicator, fecha__lte=end)
        if start:
            targets, readings = targets.filter(fecha__gte=start), readings.filter(fecha__gte=start)
        target, reading = targets.order_by('-fecha').first(), readings.order_by('-fecha').first()
        status, pct = 'Sin datos', None
        if target and reading:
            if reading.fecha < target.fecha:
                status = 'Pendiente de medición'
            else:
                met = reading.valor >= target.valor if indicator.sentido == 'aumentar' else reading.valor <= target.valor
                status = 'Cumplida' if met else 'En seguimiento'
                numerator, denominator = (reading.valor, target.valor) if indicator.sentido == 'aumentar' else (target.valor, reading.valor)
                if numerator >= 0 and denominator > 0:
                    pct = round(numerator / denominator * Decimal(100), 1)
        indicator_rows.append({'obj': indicator, 'meta': target, 'medicion': reading, 'estado': status, 'porcentaje': pct})
    return {'error': '', 'projects': project_rows, 'indicator_rows': indicator_rows, 'areas': areas, 'project_options': scoped(Proyecto, request.user), 'activities': activities, 'chart': {'labels': [r['obj'].nombre for r in project_rows], 'values': [r['avance'] for r in project_rows]}}

def inicio(request):
    data = report_data(request)
    activities = data['activities']
    data.update({'title': 'Resumen estratégico', 'total_projects': len(data['projects']), 'total_activities': activities.count(), 'complete': activities.filter(avance=100).count(), 'overdue': activities.filter(fin__lt=timezone.localdate(), avance__lt=100).count()})
    return render(request, 'dashboard.html', data)

def reportes(request):
    data = report_data(request)
    if request.GET.get('formato') == 'csv' and not data['error']:
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="novaservicios_reporte.csv"'
        response.write('\ufeff')
        writer = csv.writer(response)
        def safe(v):
            text = str(v if v is not None else '')
            return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text
        writer.writerow(['Tipo', 'Nombre', 'Área', 'Avance de actividades', 'Meta', 'Medición', 'Estado'])
        for row in data['projects']:
            p = row['obj']
            writer.writerow([safe(v) for v in ['Proyecto', p.nombre, p.objetivo.area, row['avance'], '', '', 'Sin actividades' if row['sin_actividades'] else 'Con actividades']])
        for row in data['indicator_rows']:
            writer.writerow([safe(v) for v in ['Indicador', row['obj'].nombre, row['obj'].objetivo.area, '', row['meta'].valor if row['meta'] else '', row['medicion'].valor if row['medicion'] else '', row['estado']]])
        audit(request.user, 'exportar_reporte')
        return response
    if request.GET.get('grafico') == 'quickchart':
        audit(request.user, 'consultar_quickchart', entity='reporte')
        if not data['error'] and data['projects']:
            data['quickchart_image'] = bar_chart(data['chart']) if settings.QUICKCHART_ENABLED else None
            if not data['quickchart_image']:
                data['quickchart_warning'] = 'QuickChart no está disponible. Puedes consultar el gráfico local de Chart.js.'
    data['title'] = 'Reportes y seguimiento'
    return render(request, 'reports.html', data)

@sensitive_post_parameters('nueva_clave')
def usuarios(request, pk=None):
    if role(request.user) != 'administrador':
        raise PermissionDenied
    if pk is None and request.path.endswith('/usuarios/'):
        return render(request, 'users.html', {'title': 'Usuarios y roles', 'users': get_user_model().objects.select_related('perfil__area').order_by('username')})
    user = get_object_or_404(get_user_model(), pk=pk) if pk else None
    initial = {}
    if user:
        try:
            initial = {'rol': user.perfil.rol, 'area': user.perfil.area_id}
        except Perfil.DoesNotExist:
            initial = {'rol': 'administrador' if user.is_superuser else 'colaborador'}
    form = UsuarioForm(request.POST or None, instance=user, initial=initial)
    if request.method == 'POST' and form.is_valid():
        if user and (user == request.user or user.is_superuser) and (not form.cleaned_data['is_active'] or form.cleaned_data['rol'] != 'administrador'):
            form.add_error(None, 'No puedes desactivar ni reducir el rol de esta cuenta administradora.')
        else:
            with transaction.atomic():
                saved = form.save(commit=False)
                if form.cleaned_data['nueva_clave']:
                    saved.set_password(form.cleaned_data['nueva_clave'])
                saved.save()
                Perfil.objects.update_or_create(usuario=saved, defaults={'rol': form.cleaned_data['rol'], 'area': form.cleaned_data['area']})
                audit(request.user, 'editar_usuario' if pk else 'crear_usuario', saved)
            messages.success(request, 'Usuario guardado.')
            return redirect('usuarios')
    return render(request, 'form.html', {'title': 'Editar usuario' if pk else 'Crear usuario', 'form': form, 'back': '/usuarios/'})

def bitacora(request):
    if role(request.user) != 'administrador':
        raise PermissionDenied
    qs = Bitacora.objects.select_related('usuario')
    search = request.GET.get('q', '').strip()[:100]
    if search:
        qs = qs.filter(Q(accion__icontains=search) | Q(referencia__icontains=search) | Q(usuario__username__icontains=search))
    page = Paginator(qs, 25).get_page(request.GET.get('page'))
    return render(request, 'audit.html', {'title': 'Bitácora de transacciones', 'page': page, 'q': search})
