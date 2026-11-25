from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class Nombre(models.Model):
    nombre = models.CharField(max_length=180)
    class Meta:
        abstract = True
    def __str__(self):
        return self.nombre


class Area(Nombre):
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    class Meta:
        verbose_name = 'área'


class Periodo(Nombre):
    inicio = models.DateField()
    fin = models.DateField()
    class Meta:
        abstract = True
    def clean(self):
        super().clean()
        if self.inicio and self.fin and self.fin < self.inicio:
            raise ValidationError({'fin': 'La fecha final no puede ser anterior al inicio.'})


class Plan(Periodo):
    descripcion = models.TextField(blank=True)
    def clean(self):
        super().clean()
        if self.pk and self.inicio and self.fin:
            if Proyecto.objects.filter(objetivo__plan=self).filter(models.Q(inicio__lt=self.inicio) | models.Q(fin__gt=self.fin)).exists():
                raise ValidationError('Los proyectos existentes quedarían fuera del período del plan.')
    class Meta:
        verbose_name = 'plan estratégico'
        verbose_name_plural = 'planes estratégicos'


class Objetivo(Nombre):
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    area = models.ForeignKey(Area, on_delete=models.PROTECT)
    descripcion = models.TextField(blank=True)
    def clean(self):
        super().clean()
        if self.pk and self.plan_id:
            if self.proyecto_set.filter(models.Q(inicio__lt=self.plan.inicio) | models.Q(fin__gt=self.plan.fin)).exists():
                raise ValidationError('El plan seleccionado no cubre las fechas de los proyectos del objetivo.')


class Indicador(Nombre):
    objetivo = models.ForeignKey(Objetivo, on_delete=models.PROTECT)
    unidad = models.CharField(max_length=40)
    formula = models.TextField(help_text='Describa cómo se obtiene la medición.')
    frecuencia = models.CharField(max_length=20, choices=[('mensual', 'Mensual'), ('trimestral', 'Trimestral'), ('anual', 'Anual')])
    sentido = models.CharField(max_length=12, choices=[('aumentar', 'Aumentar'), ('reducir', 'Reducir')], default='aumentar')


class Meta(models.Model):
    indicador = models.ForeignKey(Indicador, on_delete=models.PROTECT)
    fecha = models.DateField()
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['indicador', 'fecha'], name='meta_por_fecha')]
    def __str__(self):
        return f'{self.indicador}: {self.valor} ({self.fecha})'


class Medicion(models.Model):
    indicador = models.ForeignKey(Indicador, on_delete=models.PROTECT)
    fecha = models.DateField()
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    observaciones = models.TextField(blank=True)
    class Meta:
        verbose_name = 'medición'
        verbose_name_plural = 'mediciones'
        constraints = [models.UniqueConstraint(fields=['indicador', 'fecha'], name='medicion_por_fecha')]
    def __str__(self):
        return f'{self.indicador}: {self.valor} ({self.fecha})'


class Proyecto(Periodo):
    objetivo = models.ForeignKey(Objetivo, on_delete=models.PROTECT)
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    presupuesto = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    def clean(self):
        super().clean()
        if self.objetivo_id and self.inicio and self.fin:
            plan = self.objetivo.plan
            if self.inicio < plan.inicio or self.fin > plan.fin:
                raise ValidationError('El proyecto debe estar dentro del período del plan.')
        if self.pk and self.inicio and self.fin:
            if self.actividad_set.filter(models.Q(inicio__lt=self.inicio) | models.Q(fin__gt=self.fin)).exists():
                raise ValidationError('Las actividades existentes quedarían fuera de estas fechas.')


class Actividad(Periodo):
    proyecto = models.ForeignKey(Proyecto, on_delete=models.PROTECT)
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    avance = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(100)])
    def clean(self):
        super().clean()
        if self.proyecto_id and self.inicio and self.fin:
            if self.inicio < self.proyecto.inicio or self.fin > self.proyecto.fin:
                raise ValidationError('La actividad debe estar dentro del período del proyecto.')
    class Meta:
        verbose_name_plural = 'actividades'


class Recurso(Nombre):
    tipo = models.CharField(max_length=15, choices=[('humano', 'Humano'), ('material', 'Material'), ('financiero', 'Financiero')])
    unidad = models.CharField(max_length=40)


class Asignacion(models.Model):
    proyecto = models.ForeignKey(Proyecto, on_delete=models.PROTECT)
    recurso = models.ForeignKey(Recurso, on_delete=models.PROTECT)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    class Meta:
        verbose_name = 'asignación de recursos'
        verbose_name_plural = 'asignaciones de recursos'
        constraints = [models.UniqueConstraint(fields=['proyecto', 'recurso'], name='recurso_por_proyecto')]
    def __str__(self):
        return f'{self.proyecto} / {self.recurso}'


class Perfil(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='perfil')
    rol = models.CharField(max_length=20, choices=[('administrador', 'Administrador'), ('responsable', 'Responsable de área'), ('colaborador', 'Colaborador')])
    area = models.ForeignKey(Area, on_delete=models.PROTECT, null=True, blank=True)
    def clean(self):
        if self.rol != 'administrador' and not self.area_id:
            raise ValidationError({'area': 'Este rol requiere un área.'})
    def __str__(self):
        return f'{self.usuario} — {self.get_rol_display()}'


class Bitacora(models.Model):
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    accion = models.CharField(max_length=40)
    entidad = models.CharField(max_length=60)
    referencia = models.CharField(max_length=180, blank=True)
    class Meta:
        ordering = ['-fecha', '-pk']
        verbose_name = 'bitácora'


class IntentoAcceso(models.Model):
    clave = models.CharField(max_length=64, unique=True)
    intentos = models.PositiveIntegerField(default=0)
    inicio = models.DateTimeField()


class CodigoRecuperacion(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64)
    usado = models.BooleanField(default=False)
