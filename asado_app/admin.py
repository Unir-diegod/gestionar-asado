from django import forms
from django.contrib import admin

from .models import Asado, Invitado, ItemCompra, RolAsado, Tarea
from .permissions import usuario_puede_administrar


class InvitadoAdminForm(forms.ModelForm):
    class Meta:
        model = Invitado
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()
        asado = cleaned_data.get('asado')
        roles = cleaned_data.get('roles')
        if asado and roles and roles.exclude(asado=asado).exists():
            self.add_error(
                'roles',
                'Los roles asignados deben pertenecer al mismo evento.',
            )
        return cleaned_data


class AsadoAppModelAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        return usuario_puede_administrar(request.user)

    def has_view_permission(self, request, obj=None):
        return usuario_puede_administrar(request.user)

    def has_add_permission(self, request):
        return usuario_puede_administrar(request.user)

    def has_change_permission(self, request, obj=None):
        return usuario_puede_administrar(request.user)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(Asado)
class AsadoAdmin(AsadoAppModelAdmin):
    list_display = ('titulo', 'fecha_evento', 'lugar', 'activo')
    list_filter = ('activo',)
    search_fields = ('titulo', 'lugar')


@admin.register(Invitado)
class InvitadoAdmin(AsadoAppModelAdmin):
    form = InvitadoAdminForm
    list_display = ('nombre', 'asado', 'cuota_asignada', 'cuota_pagada', 'activo')
    list_filter = ('asado', 'cuota_pagada', 'activo')
    search_fields = ('nombre', 'telefono')
    filter_horizontal = ('roles',)


@admin.register(ItemCompra)
class ItemCompraAdmin(AsadoAppModelAdmin):
    list_display = ('nombre_item', 'asado', 'cantidad', 'comprado', 'activo')
    list_filter = ('asado', 'comprado', 'activo')
    search_fields = ('nombre_item',)


@admin.register(RolAsado)
class RolAsadoAdmin(AsadoAppModelAdmin):
    list_display = ('nombre', 'asado', 'activo')
    list_filter = ('asado', 'activo')
    search_fields = ('nombre', 'descripcion')


@admin.register(Tarea)
class TareaAdmin(AsadoAppModelAdmin):
    list_display = ('titulo', 'asado', 'asignada_a', 'estado', 'activo')
    list_filter = ('asado', 'estado', 'activo')
    search_fields = ('titulo', 'descripcion')
