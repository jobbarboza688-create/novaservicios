from django.contrib.auth import get_user_model
from django.db.models import Q
from .models import Area, Plan, Objetivo, Indicador, Meta, Medicion, Proyecto, Actividad, Recurso, Asignacion, Perfil, Bitacora

MODULES = {
    'areas': (Area, 'Áreas', ['nombre', 'responsable']),
    'planes': (Plan, 'Planes estratégicos', ['nombre', 'inicio', 'fin']),
    'objetivos': (Objetivo, 'Objetivos', ['nombre', 'plan', 'area']),
    'indicadores': (Indicador, 'Indicadores', ['nombre', 'objetivo', 'unidad', 'frecuencia', 'sentido']),
    'metas': (Meta, 'Metas', ['indicador', 'fecha', 'valor']),
    'mediciones': (Medicion, 'Mediciones', ['indicador', 'fecha', 'valor']),
    'proyectos': (Proyecto, 'Proyectos', ['nombre', 'objetivo', 'responsable', 'inicio', 'fin', 'presupuesto']),
    'actividades': (Actividad, 'Actividades', ['nombre', 'proyecto', 'responsable', 'fin', 'avance']),
    'recursos': (Recurso, 'Recursos', ['nombre', 'tipo', 'unidad']),
    'asignaciones': (Asignacion, 'Asignación de recursos', ['proyecto', 'recurso', 'cantidad']),
}

def role(user):
    if not user.is_authenticated:
        return ''
    if user.is_superuser:
        return 'administrador'
    try:
        return user.perfil.rol
    except Perfil.DoesNotExist:
        return ''

def area_id(user):
    try:
        return user.perfil.area_id
    except Perfil.DoesNotExist:
        return None

def scoped(model, user):
    qs = model.objects.all()
    if role(user) == 'administrador':
        return qs
    area = area_id(user)
    if not area or not role(user):
        return qs.none()
    if model == get_user_model():
        return qs.filter(perfil__area_id=area, is_active=True)
    paths = {Area: 'pk', Objetivo: 'area_id', Indicador: 'objetivo__area_id', Meta: 'indicador__objetivo__area_id', Medicion: 'indicador__objetivo__area_id', Proyecto: 'objetivo__area_id', Actividad: 'proyecto__objetivo__area_id', Asignacion: 'proyecto__objetivo__area_id'}
    if model in paths:
        qs = qs.filter(**{paths[model]: area})
    elif model == Plan:
        qs = qs.filter(objetivo__area_id=area).distinct()
    elif model == Recurso:
        qs = qs.filter(asignacion__proyecto__objetivo__area_id=area).distinct()
    else:
        return qs.none()
    if role(user) == 'colaborador':
        if model == Actividad:
            qs = qs.filter(responsable=user)
        elif model == Proyecto:
            qs = qs.filter(Q(responsable=user) | Q(actividad__responsable=user)).distinct()
        elif model == Asignacion:
            qs = qs.filter(proyecto__in=scoped(Proyecto, user))
        elif model == Recurso:
            qs = qs.filter(asignacion__proyecto__in=scoped(Proyecto, user)).distinct()
    return qs

def can_write(user, key, action='edit'):
    r = role(user)
    if r == 'administrador':
        return True
    if r == 'responsable':
        return key in {'objetivos', 'indicadores', 'metas', 'mediciones', 'proyectos', 'actividades', 'asignaciones'}
    return r == 'colaborador' and key == 'actividades' and action == 'edit'

def audit(user, action, obj=None, entity='sesión', reference=''):
    Bitacora.objects.create(usuario=user if user and user.is_authenticated else None, accion=action, entidad=obj._meta.verbose_name if obj is not None else entity, referencia=str(obj)[:180] if obj is not None else reference[:180])

def navigation(request):
    return {'menu': [(k, v[1]) for k, v in MODULES.items()], 'rol': role(request.user), 'rol_label': {'administrador': 'Administrador', 'responsable': 'Responsable de área', 'colaborador': 'Colaborador'}.get(role(request.user), '')}
