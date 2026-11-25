import base64
import hashlib
import io
import secrets
import time
from datetime import timedelta
import qrcode
import qrcode.image.svg
import django_otp
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.debug import sensitive_post_parameters
from django_otp.plugins.otp_totp.models import TOTPDevice
from .models import IntentoAcceso, CodigoRecuperacion
from .access import audit

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def throttle_key(request, username):
    return digest(username.casefold())

def blocked(key):
    record = IntentoAcceso.objects.filter(clave=key).first()
    return bool(record and record.intentos >= 5 and record.inicio > timezone.now() - timedelta(minutes=10))

def failed(key):
    with transaction.atomic():
        obj, _ = IntentoAcceso.objects.select_for_update().get_or_create(clave=key, defaults={'inicio': timezone.now()})
        if obj.inicio < timezone.now() - timedelta(minutes=10):
            obj.inicio, obj.intentos = timezone.now(), 0
        obj.intentos += 1
        obj.save()

@sensitive_post_parameters('password')
def ingresar(request):
    if request.user.is_authenticated and request.user.is_verified():
        return redirect('inicio')
    error = ''
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()[:150]
        key = throttle_key(request, username)
        if blocked(key):
            error = 'Demasiados intentos. Espera diez minutos e inténtalo de nuevo.'
        else:
            user = authenticate(request, username=username, password=request.POST.get('password', ''))
            if user:
                request.session.flush()
                request.session['pending_user'] = user.pk
                request.session['pending_since'] = time.time()
                request.session['pending_hash'] = user.get_session_auth_hash()
                if not TOTPDevice.objects.filter(user=user).exists():
                    TOTPDevice.objects.create(user=user, name='Autenticador principal', confirmed=False)
                return redirect('verificar')
            failed(key)
            audit(None, 'acceso_fallido', reference='Credenciales rechazadas')
            error = 'No se pudo iniciar sesión con esos datos.'
    return render(request, 'login.html', {'error': error})

def pending_user(request):
    if time.time() - request.session.get('pending_since', 0) > 300:
        return None
    user = get_user_model().objects.filter(pk=request.session.get('pending_user'), is_active=True).first()
    if user and secrets.compare_digest(request.session.get('pending_hash', ''), user.get_session_auth_hash()):
        return user
    return None

@sensitive_post_parameters('codigo')
def verificar(request):
    user = pending_user(request)
    if not user:
        return redirect('ingresar')
    device = TOTPDevice.objects.filter(user=user).order_by('-confirmed', 'pk').first()
    if not device:
        return redirect('ingresar')
    error = ''
    key = throttle_key(request, user.username)
    if request.method == 'POST':
        if blocked(key):
            error = 'Demasiados intentos. Espera diez minutos.'
        else:
            code = request.POST.get('codigo', '').replace(' ', '').strip()
            valid, used_recovery = False, False
            with transaction.atomic():
                device = TOTPDevice.objects.select_for_update().get(pk=device.pk)
                if device.confirmed and len(code) > 6:
                    recovery = CodigoRecuperacion.objects.select_for_update().filter(usuario=user, digest=digest(code), usado=False).first()
                    if recovery:
                        recovery.usado = True
                        recovery.save()
                        valid, used_recovery = True, True
                else:
                    valid = device.verify_token(code)
                if valid:
                    enrolled = not device.confirmed
                    device.confirmed = True
                    device.save()
                    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                    django_otp.login(request, device)
                    for name in ('pending_user', 'pending_since', 'pending_hash'):
                        request.session.pop(name, None)
                    IntentoAcceso.objects.filter(clave=key).delete()
                    audit(user, 'acceso_2fa_recuperacion' if used_recovery else 'acceso_2fa')
                    if enrolled:
                        audit(user, 'activar_2fa')
                        request.session['recovery_codes'] = new_codes(user)
                        return redirect('recuperacion')
                    return redirect('inicio')
            failed(key)
            audit(user, 'codigo_2fa_rechazado')
            error = 'Código inválido, utilizado o temporalmente bloqueado. Espera al siguiente código.'
    qr = ''
    if not device.confirmed:
        img = qrcode.make(device.config_url, image_factory=qrcode.image.svg.SvgPathImage)
        stream = io.BytesIO()
        img.save(stream)
        qr = base64.b64encode(stream.getvalue()).decode()
    return render(request, 'verify.html', {'error': error, 'setup': not device.confirmed, 'qr': qr, 'account': user.username})

def new_codes(user):
    CodigoRecuperacion.objects.filter(usuario=user).delete()
    codes = [secrets.token_hex(8) for _ in range(8)]
    CodigoRecuperacion.objects.bulk_create([CodigoRecuperacion(usuario=user, digest=digest(c)) for c in codes])
    return codes

@require_POST
def salir(request):
    if request.user.is_authenticated:
        audit(request.user, 'cerrar_sesion')
    logout(request)
    return redirect('ingresar')

def recuperacion(request):
    return render(request, 'recovery.html', {'codes': request.session.pop('recovery_codes', [])})

@sensitive_post_parameters()
def seguridad(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        audit(user, 'cambiar_contraseña')
        messages.success(request, 'Contraseña actualizada.')
        return redirect('seguridad')
    return render(request, 'form.html', {'form': form, 'title': 'Cambiar contraseña', 'back': '/'})
