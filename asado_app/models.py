import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Asado(models.Model):
    titulo = models.CharField(
        'título',
        max_length=120,
        default='Asado del Fin de Semana',
    )
    fecha_evento = models.DateTimeField('fecha y hora del evento')
    lugar = models.CharField(max_length=150, blank=True, default='')
    presupuesto_objetivo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    notas = models.TextField(blank=True, default='')
    creado_en = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ('-fecha_evento', '-pk')
        verbose_name = 'asado'
        verbose_name_plural = 'asados'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(presupuesto_objetivo__gte=0),
                name='asado_presupuesto_nonneg',
            ),
        ]

    def __str__(self):
        return self.titulo

    @property
    def total_compras_estimadas(self):
        return sum(
            (
                item.subtotal_estimado
                for item in self.items_compra.filter(activo=True)
            ),
            Decimal('0.00'),
        )

    @property
    def total_recaudado(self):
        total = self.invitados.filter(activo=True, cuota_pagada=True).aggregate(
            total=Sum('cuota_asignada')
        )['total']
        return total if total is not None else Decimal('0.00')


class RolAsado(models.Model):
    asado = models.ForeignKey(
        Asado,
        on_delete=models.CASCADE,
        related_name='roles',
    )
    nombre = models.CharField(max_length=80)
    descripcion = models.TextField(blank=True, default='')
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ('nombre', 'pk')
        verbose_name = 'rol del asado'
        verbose_name_plural = 'roles del asado'
        constraints = [
            models.UniqueConstraint(
                fields=('asado', 'nombre'),
                name='rol_asado_nombre_unique',
            ),
        ]

    def __str__(self):
        return self.nombre


class Invitado(models.Model):
    asado = models.ForeignKey(
        Asado,
        on_delete=models.CASCADE,
        related_name='invitados',
    )
    nombre = models.CharField(max_length=120)
    telefono = models.CharField(max_length=30, blank=True, default='')
    token_acceso = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )
    cuota_asignada = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    cuota_pagada = models.BooleanField(default=False)
    fecha_pago = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    roles = models.ManyToManyField(
        RolAsado,
        blank=True,
        related_name='invitados',
    )

    class Meta:
        ordering = ('nombre', 'pk')
        verbose_name = 'invitado'
        verbose_name_plural = 'invitados'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cuota_asignada__gte=0),
                name='invitado_cuota_nonneg',
            ),
        ]

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        if self.cuota_pagada:
            if self.fecha_pago is None:
                self.fecha_pago = timezone.localdate()
        else:
            self.fecha_pago = None
        super().save(*args, **kwargs)


class ItemCompra(models.Model):
    asado = models.ForeignKey(
        Asado,
        on_delete=models.CASCADE,
        related_name='items_compra',
    )
    nombre_item = models.CharField('artículo', max_length=120)
    cantidad = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    unidad = models.CharField(max_length=30, default='und')
    precio_unitario_estimado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    comprado = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)
    responsable_compra = models.ForeignKey(
        Invitado,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='compras_asignadas',
    )

    class Meta:
        ordering = ('nombre_item', 'pk')
        verbose_name = 'ítem de compra'
        verbose_name_plural = 'ítems de compra'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0),
                name='item_cantidad_positive',
            ),
            models.CheckConstraint(
                condition=models.Q(precio_unitario_estimado__gte=0),
                name='item_precio_nonneg',
            ),
        ]

    def __str__(self):
        return self.nombre_item

    @property
    def subtotal_estimado(self):
        return self.cantidad * self.precio_unitario_estimado

    def clean(self):
        if (
            self.responsable_compra_id
            and self.asado_id
            and self.responsable_compra.asado_id != self.asado_id
        ):
            raise ValidationError({
                'responsable_compra':
                    'El responsable debe pertenecer al mismo asado.'
            })


class Tarea(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente'
        EN_PROGRESO = 'EN_PROGRESO', 'En progreso'
        COMPLETADA = 'COMPLETADA', 'Completada'

    asado = models.ForeignKey(
        Asado,
        on_delete=models.CASCADE,
        related_name='tareas',
    )
    titulo = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, default='')
    asignada_a = models.ForeignKey(
        Invitado,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tareas_asignadas',
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ('estado', 'titulo', 'pk')
        verbose_name = 'tarea'
        verbose_name_plural = 'tareas'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    estado__in=('PENDIENTE', 'EN_PROGRESO', 'COMPLETADA')
                ),
                name='tarea_estado_valid',
            ),
        ]

    def __str__(self):
        return self.titulo

    def clean(self):
        if (
            self.asignada_a_id
            and self.asado_id
            and self.asignada_a.asado_id != self.asado_id
        ):
            raise ValidationError({
                'asignada_a':
                    'La persona asignada debe pertenecer al mismo asado.'
            })
