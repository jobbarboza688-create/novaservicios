"""Caso reproducible de depuración sin modificar los datos persistidos."""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.core.exceptions import ValidationError
from gestion.models import Actividad

actividad = Actividad.objects.first()
if actividad is None:
    raise RuntimeError('Carga los datos de demostración antes de depurar.')
avance_original = actividad.avance
avance_propuesto = 125
actividad.avance = avance_propuesto
breakpoint()  # Inspeccionar avance_original, avance_propuesto y actividad.avance.
try:
    actividad.full_clean()
except ValidationError as error:
    print('VALIDACION CORRECTA:', error.message_dict)
actividad.refresh_from_db()
print('DATO PERSISTIDO SIN CAMBIOS:', actividad.avance == avance_original)
