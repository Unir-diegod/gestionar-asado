from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q

from .models import Asado, Invitado, ItemCompra, RolAsado, Tarea
from .permissions import ADMIN_GROUP_NAME


class OrganizadorLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Usuario'
        self.fields['password'].label = 'Contraseña'
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'autocomplete': 'username',
            'autofocus': True,
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'autocomplete': 'current-password',
        })

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not (
            user.is_superuser
            or user.groups.filter(name=ADMIN_GROUP_NAME).exists()
        ):
            raise forms.ValidationError(
                'Esta cuenta no pertenece al grupo administrador.',
                code='no_administrator_role',
            )


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css_class = (
                'form-check-input'
                if isinstance(widget, forms.CheckboxInput)
                else 'form-select'
                if isinstance(widget, (forms.Select, forms.SelectMultiple))
                else 'form-control'
            )
            widget.attrs['class'] = ' '.join(
                filter(None, (widget.attrs.get('class'), css_class))
            )


class AsadoForm(BootstrapModelForm):
    class Meta:
        model = Asado
        fields = (
            'titulo',
            'fecha_evento',
            'lugar',
            'presupuesto_objetivo',
            'notas',
        )
        widgets = {
            'fecha_evento': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'},
            ),
            'notas': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha_evento'].input_formats = ['%Y-%m-%dT%H:%M']


class InvitadoForm(BootstrapModelForm):
    class Meta:
        model = Invitado
        fields = ('nombre', 'telefono', 'cuota_asignada', 'roles')
        widgets = {
            'roles': forms.SelectMultiple(attrs={'size': 4}),
        }

    def __init__(self, *args, asado=None, **kwargs):
        super().__init__(*args, **kwargs)
        if asado is None and self.instance.pk:
            asado = self.instance.asado
        if asado:
            assigned_ids = (
                self.instance.roles.values_list('pk', flat=True)
                if self.instance.pk
                else ()
            )
            roles = RolAsado.objects.filter(asado=asado)
            self.fields['roles'].queryset = roles.filter(
                Q(activo=True) | Q(pk__in=assigned_ids)
            )
        else:
            self.fields['roles'].queryset = RolAsado.objects.none()


class RolAsadoForm(BootstrapModelForm):
    class Meta:
        model = RolAsado
        fields = ('nombre', 'descripcion')
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, asado=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.asado = asado or (
            self.instance.asado if self.instance.pk else None
        )

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        if self.asado:
            roles = RolAsado.objects.filter(
                asado=self.asado,
                nombre__iexact=nombre,
            )
            if self.instance.pk:
                roles = roles.exclude(pk=self.instance.pk)
            if roles.exists():
                raise forms.ValidationError(
                    'Ya existe un rol con ese nombre en este evento.'
                )
        return nombre


class ItemCompraForm(BootstrapModelForm):
    class Meta:
        model = ItemCompra
        fields = (
            'nombre_item',
            'cantidad',
            'unidad',
            'precio_unitario_estimado',
            'responsable_compra',
        )

    def __init__(self, *args, asado=None, **kwargs):
        super().__init__(*args, **kwargs)
        if asado:
            responsable_id = self.instance.responsable_compra_id
            invitados = Invitado.objects.filter(asado=asado)
            self.fields['responsable_compra'].queryset = (
                invitados.filter(Q(activo=True) | Q(pk=responsable_id))
                if responsable_id
                else invitados.filter(activo=True)
            )
        else:
            self.fields['responsable_compra'].queryset = Invitado.objects.none()
        self.fields['responsable_compra'].required = False


class TareaForm(BootstrapModelForm):
    class Meta:
        model = Tarea
        fields = ('titulo', 'descripcion', 'asignada_a', 'estado')
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, asado=None, **kwargs):
        super().__init__(*args, **kwargs)
        if asado:
            asignado_id = self.instance.asignada_a_id
            invitados = Invitado.objects.filter(asado=asado)
            self.fields['asignada_a'].queryset = (
                invitados.filter(Q(activo=True) | Q(pk=asignado_id))
                if asignado_id
                else invitados.filter(activo=True)
            )
        else:
            self.fields['asignada_a'].queryset = Invitado.objects.none()
        self.fields['asignada_a'].required = False
