from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice
from gestion.models import CodigoRecuperacion
from gestion.access import audit

class Command(BaseCommand):
    help = 'Restablecimiento local de 2FA; requiere control de la instalación.'
    def add_arguments(self, parser):
        parser.add_argument('usuario')
        parser.add_argument('--confirmar', action='store_true')
    @transaction.atomic
    def handle(self, *args, **options):
        if not options['confirmar']:
            raise CommandError('Agrega --confirmar después de verificar la identidad del titular.')
        user = get_user_model().objects.filter(username=options['usuario']).first()
        if not user:
            raise CommandError('Usuario no encontrado.')
        TOTPDevice.objects.filter(user=user).delete()
        CodigoRecuperacion.objects.filter(usuario=user).delete()
        audit(user, 'restablecer_2fa_local')
        self.stdout.write('Segundo factor restablecido. La contraseña sigue siendo obligatoria para configurar uno nuevo.')
