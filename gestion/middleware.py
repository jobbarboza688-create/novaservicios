from django.shortcuts import redirect
from django.http import HttpResponseForbidden
from .access import role

class AccesoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        public = request.path in {'/ingresar/', '/verificar/', '/salir/'} or request.path.startswith('/static/')
        if not public:
            if not request.user.is_authenticated or not request.user.is_verified():
                return redirect('ingresar')
            if not role(request.user):
                return HttpResponseForbidden('La cuenta no tiene un rol asignado. Contacta al administrador.')
            if request.path.startswith('/admin/') and not request.user.is_superuser:
                return HttpResponseForbidden('Administración técnica reservada.')
        response = self.get_response(request)
        if not request.path.startswith('/static/'):
            response['Cache-Control'] = 'no-store'
        return response
