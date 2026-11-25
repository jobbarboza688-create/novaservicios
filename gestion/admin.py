from django.contrib import admin
from django.contrib.admin.models import LogEntry
from .models import Area, Plan, Objetivo, Indicador, Meta, Medicion, Proyecto, Actividad, Recurso, Asignacion
from .access import audit

class GestionAdmin(admin.ModelAdmin):
    def log_addition(self, request, obj, message):
        audit(request.user, 'crear_admin', obj)
        return super().log_addition(request, obj, message)
    def log_change(self, request, obj, message):
        audit(request.user, 'editar_admin', obj)
        return super().log_change(request, obj, message)
    def log_deletions(self, request, queryset):
        for obj in queryset:
            audit(request.user, 'eliminar_admin', obj)
        return super().log_deletions(request, queryset)

admin.site.site_header = 'NovaServicios · Planificación estratégica'
admin.site.site_title = 'NovaServicios'
admin.site.index_title = 'Gestión institucional'
for model in (Area, Plan, Objetivo, Indicador, Meta, Medicion, Proyecto, Actividad, Recurso, Asignacion):
    admin.site.register(model, GestionAdmin)

@admin.register(LogEntry)
class BitacoraAdmin(admin.ModelAdmin):
    list_display = ['action_time', 'user', 'content_type', 'object_repr', 'action_flag']
    list_filter = ['action_flag', 'content_type']
    search_fields = ['object_repr', 'user__username']
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser
