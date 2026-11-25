from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .access import scoped, role
from .models import Perfil

def record_form(model, user, data=None, instance=None):
    fields = ['avance'] if role(user) == 'colaborador' else '__all__'
    cls = forms.modelform_factory(model, fields=fields)
    form = cls(data, instance=instance)
    for name, field in form.fields.items():
        if isinstance(field, forms.ModelChoiceField):
            # Plans and resource catalog can be selected by area managers, even before linkage.
            related = field.queryset.model
            if role(user) == 'responsable' and related.__name__ in {'Plan', 'Recurso'}:
                field.queryset = related.objects.all()
            else:
                field.queryset = scoped(related, user)
        if isinstance(field, forms.DateField):
            field.widget = forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})
        if isinstance(field.widget, forms.Textarea):
            field.widget.attrs['rows'] = 3
    return form

class UsuarioForm(forms.ModelForm):
    rol = forms.ChoiceField(choices=Perfil._meta.get_field('rol').choices)
    area = forms.ModelChoiceField(queryset=Perfil._meta.get_field('area').related_model.objects.all(), required=False, label='Área')
    nueva_clave = forms.CharField(widget=forms.PasswordInput, required=False, label='Contraseña nueva', help_text='Obligatoria al crear. En edición, dejar vacía para conservar la actual.')
    class Meta:
        model = get_user_model()
        fields = ['username', 'first_name', 'last_name', 'email', 'is_active']
    def clean(self):
        data = super().clean()
        if data.get('rol') != 'administrador' and not data.get('area'):
            self.add_error('area', 'Selecciona un área para este rol.')
        password = data.get('nueva_clave')
        if not self.instance.pk and not password:
            self.add_error('nueva_clave', 'Ingresa una contraseña.')
        if password:
            try:
                candidate = get_user_model()(username=data.get('username', ''), first_name=data.get('first_name', ''), last_name=data.get('last_name', ''), email=data.get('email', ''))
                validate_password(password, candidate)
            except ValidationError as exc:
                self.add_error('nueva_clave', exc)
        return data
