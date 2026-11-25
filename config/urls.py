from django.contrib import admin
from django.urls import path
from gestion import views, auth_views

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('ingresar/', auth_views.ingresar, name='ingresar'),
    path('verificar/', auth_views.verificar, name='verificar'),
    path('salir/', auth_views.salir, name='salir'),
    path('seguridad/', auth_views.seguridad, name='seguridad'),
    path('recuperacion/', auth_views.recuperacion, name='recuperacion'),
    path('gestion/<slug:key>/', views.listado, name='listado'),
    path('gestion/<slug:key>/crear/', views.editar, name='crear'),
    path('gestion/<slug:key>/<int:pk>/editar/', views.editar, name='editar'),
    path('gestion/<slug:key>/<int:pk>/eliminar/', views.eliminar, name='eliminar'),
    path('reportes/', views.reportes, name='reportes'),
    path('usuarios/', views.usuarios, name='usuarios'),
    path('usuarios/crear/', views.usuarios, name='usuario_crear'),
    path('usuarios/<int:pk>/editar/', views.usuarios, name='usuario_editar'),
    path('bitacora/', views.bitacora, name='bitacora'),
    path('admin/', admin.site.urls),
]
