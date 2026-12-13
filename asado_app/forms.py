from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q

from .models import Asado, Invitado, ItemCompra, Tarea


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
        fields = ('nombre', 'telefono', 'cuota_asignada')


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
