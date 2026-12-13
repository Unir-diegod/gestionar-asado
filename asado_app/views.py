from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.db import transaction
from django.http import HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods,
)

from .forms import (
    AsadoForm,
    InvitadoForm,
    ItemCompraForm,
    RolAsadoForm,
    TareaForm,
)
from .models import Asado, Invitado, ItemCompra, RolAsado, Tarea
from .permissions import administrador_requerido


def _asado_actual(request):
    asados_activos = Asado.objects.filter(activo=True).order_by('-creado_en', '-pk')
    asado_id = request.GET.get('asado') or request.POST.get('asado_id')
    if asado_id:
        return get_object_or_404(asados_activos, pk=asado_id)
    return asados_activos.first()


def _contexto_admin(asado, **extra):
    context = {
        'asado': asado,
        'asados_activos': Asado.objects.filter(activo=True).order_by(
            '-creado_en',
            '-pk',
        ),
    }
    context.update(extra)
    return context


def _url_modulo(route_name, asado):
    url = reverse(route_name)
    if asado:
        return f'{url}?{urlencode({"asado": asado.pk})}'
    return url


def _redirigir_modulo(route_name, asado):
    return HttpResponseRedirect(_url_modulo(route_name, asado))


def _porcentaje(parte, total):
    if not total:
        return 0
    return min(100, int(parte * 100 / total))


def _render_editor(request, asado, form, titulo, descripcion, cancel_url):
    return render(
        request,
        'asado_app/editar_registro.html',
        _contexto_admin(
            asado,
            form=form,
            titulo_editor=titulo,
            descripcion_editor=descripcion,
            cancel_url=cancel_url,
        ),
    )


@administrador_requerido
@require_GET
def panel_admin(request):
    asado = _asado_actual(request)
    contexto = _contexto_admin(
        asado,
        total_invitados=0,
        invitados_pagados=0,
        invitados_pendientes=0,
        total_recaudado=Decimal('0.00'),
        total_compras=Decimal('0.00'),
        porcentaje_recaudado=0,
        porcentaje_compras=0,
        total_tareas=0,
        tareas_completadas=0,
        tareas_pendientes=0,
        items_recientes=(),
        tareas_recientes=(),
    )

    if asado:
        invitados = asado.invitados.filter(activo=True)
        total_compras = asado.total_compras_estimadas
        total_recaudado = asado.total_recaudado
        contexto.update({
            'total_invitados': invitados.count(),
            'invitados_pagados': invitados.filter(cuota_pagada=True).count(),
            'invitados_pendientes': invitados.filter(cuota_pagada=False).count(),
            'total_recaudado': total_recaudado,
            'total_compras': total_compras,
            'total_tareas': asado.tareas.filter(activo=True).count(),
            'tareas_completadas': asado.tareas.filter(
                activo=True,
                estado=Tarea.Estado.COMPLETADA,
            ).count(),
            'tareas_pendientes': asado.tareas.filter(activo=True).exclude(
                estado=Tarea.Estado.COMPLETADA
            ).count(),
            'items_recientes': asado.items_compra.filter(activo=True)[:5],
            'tareas_recientes': asado.tareas.filter(
                activo=True
            ).select_related('asignada_a')[:5],
        })
        contexto['porcentaje_recaudado'] = _porcentaje(
            total_recaudado,
            asado.presupuesto_objetivo,
        )
        contexto['porcentaje_compras'] = _porcentaje(
            total_compras,
            asado.presupuesto_objetivo,
        )

    return render(request, 'asado_app/panel_admin.html', contexto)


@administrador_requerido
@require_GET
def gestionar_evento(request):
    return render(
        request,
        'asado_app/gestionar_evento.html',
        _contexto_admin(
            _asado_actual(request),
            eventos=Asado.objects.order_by('-creado_en', '-pk'),
        ),
    )


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def crear_evento(request):
    form = AsadoForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        evento = form.save()
        messages.success(request, f'Se creó el evento «{evento.titulo}».')
        return redirect('gestionar_evento')
    return _render_editor(
        request,
        None,
        form,
        'Crear evento',
        'Registra un nuevo asado. Los demás eventos activos se conservarán.',
        reverse('gestionar_evento'),
    )


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def editar_evento(request, pk):
    evento = get_object_or_404(Asado, pk=pk)
    form = AsadoForm(
        request.POST if request.method == 'POST' else None,
        instance=evento,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Se actualizaron los datos del evento.')
        return redirect('gestionar_evento')
    return _render_editor(
        request,
        evento if evento.activo else None,
        form,
        'Editar evento',
        'Actualiza los datos del evento sin afectar sus invitados ni registros.',
        reverse('gestionar_evento'),
    )


@administrador_requerido
@require_POST
def alternar_estado_evento(request, pk):
    evento = get_object_or_404(Asado, pk=pk)
    evento.activo = not evento.activo
    evento.save(update_fields=('activo',))
    if evento.activo:
        messages.success(request, f'«{evento.titulo}» está activo nuevamente.')
    else:
        messages.warning(
            request,
            f'«{evento.titulo}» quedó inhabilitado; sus datos se conservaron.',
        )
    return redirect('gestionar_evento')


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def gestionar_roles(request):
    asado = _asado_actual(request)
    form = RolAsadoForm(
        request.POST if request.method == 'POST' else None,
        asado=asado,
    )

    if request.method == 'POST':
        if asado is None:
            messages.error(request, 'Primero crea o activa un evento.')
            return redirect('gestionar_evento')
        if form.is_valid():
            rol = form.save(commit=False)
            rol.asado = asado
            rol.save()
            messages.success(request, f'Se creó el rol «{rol.nombre}».')
            return _redirigir_modulo('gestionar_roles', asado)

    return render(
        request,
        'asado_app/gestionar_roles.html',
        _contexto_admin(
            asado,
            form=form,
            roles=(
                asado.roles.filter(activo=True)
                if asado else ()
            ),
            roles_inactivos=(
                asado.roles.filter(activo=False)
                if asado else ()
            ),
        ),
    )


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def editar_rol(request, pk):
    rol = get_object_or_404(
        RolAsado.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    form = RolAsadoForm(
        request.POST if request.method == 'POST' else None,
        instance=rol,
        asado=rol.asado,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Se actualizaron los datos del rol.')
        return _redirigir_modulo('gestionar_roles', rol.asado)
    return _render_editor(
        request,
        rol.asado,
        form,
        'Editar rol',
        'Actualiza el nombre o la descripción de esta responsabilidad.',
        _url_modulo('gestionar_roles', rol.asado),
    )


@administrador_requerido
@require_POST
def alternar_estado_rol(request, pk):
    rol = get_object_or_404(
        RolAsado.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    rol.activo = not rol.activo
    rol.save(update_fields=('activo',))
    mensaje = (
        f'«{rol.nombre}» está activo nuevamente.'
        if rol.activo
        else f'«{rol.nombre}» quedó inhabilitado.'
    )
    messages.success(request, mensaje)
    return _redirigir_modulo('gestionar_roles', rol.asado)


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def gestionar_invitados(request):
    asado = _asado_actual(request)
    form = InvitadoForm(asado=asado)

    if request.method == 'POST':
        if asado is None:
            messages.error(request, 'Primero crea o activa un evento.')
            return redirect('gestionar_evento')

        action = request.POST.get('action')
        if action == 'agregar_invitado':
            form = InvitadoForm(request.POST, asado=asado)
            if form.is_valid():
                invitado = form.save(commit=False)
                invitado.asado = asado
                invitado.save()
                form.save_m2m()
                messages.success(request, 'Se agregó el invitado.')
                return _redirigir_modulo('gestionar_invitados', asado)
        elif action == 'alternar_pago':
            invitado = get_object_or_404(
                asado.invitados.filter(activo=True),
                pk=request.POST.get('invitado_id'),
            )
            invitado.cuota_pagada = not invitado.cuota_pagada
            invitado.save(update_fields=('cuota_pagada', 'fecha_pago'))
            messages.success(request, 'Se actualizó el estado del pago.')
            return _redirigir_modulo('gestionar_invitados', asado)
        elif action == 'recalcular_cuotas':
            invitados = list(asado.invitados.filter(activo=True).order_by('pk'))
            if not invitados:
                messages.warning(
                    request,
                    'Agrega invitados activos antes de repartir las cuotas.',
                )
                return _redirigir_modulo('gestionar_invitados', asado)
            total_centavos = int(asado.presupuesto_objetivo * 100)
            cuota_base, sobrantes = divmod(total_centavos, len(invitados))
            with transaction.atomic():
                for index, invitado in enumerate(invitados):
                    centavos = cuota_base + (1 if index < sobrantes else 0)
                    invitado.cuota_asignada = Decimal(centavos) / Decimal('100')
                Invitado.objects.bulk_update(invitados, ('cuota_asignada',))
            messages.success(request, 'Las cuotas se repartieron equitativamente.')
            return _redirigir_modulo('gestionar_invitados', asado)
        else:
            return HttpResponseBadRequest('Acción no válida.')

    invitados_activos = asado.invitados.filter(activo=True) if asado else ()
    return render(
        request,
        'asado_app/gestionar_invitados.html',
        _contexto_admin(
            asado,
            form=form,
            invitados=invitados_activos,
            invitados_inactivos=(
                asado.invitados.filter(activo=False) if asado else ()
            ),
            total_invitados=invitados_activos.count() if asado else 0,
            invitados_pagados=(
                invitados_activos.filter(cuota_pagada=True).count() if asado else 0
            ),
            invitados_pendientes=(
                invitados_activos.filter(cuota_pagada=False).count() if asado else 0
            ),
        ),
    )


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def editar_invitado(request, pk):
    invitado = get_object_or_404(
        Invitado.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    form = InvitadoForm(
        request.POST if request.method == 'POST' else None,
        instance=invitado,
        asado=invitado.asado,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Se actualizaron los datos del invitado.')
        return _redirigir_modulo('gestionar_invitados', invitado.asado)
    return _render_editor(
        request,
        invitado.asado,
        form,
        'Editar invitado',
        'Actualiza el nombre, teléfono o cuota asignada.',
        _url_modulo('gestionar_invitados', invitado.asado),
    )


@administrador_requerido
@require_POST
def alternar_estado_invitado(request, pk):
    invitado = get_object_or_404(
        Invitado.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    invitado.activo = not invitado.activo
    invitado.save(update_fields=('activo',))
    if invitado.activo:
        messages.success(request, f'{invitado.nombre} está activo nuevamente.')
    else:
        messages.warning(
            request,
            f'{invitado.nombre} quedó inhabilitado y su enlace privado ya no funciona.',
        )
    return _redirigir_modulo('gestionar_invitados', invitado.asado)


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def gestionar_compras(request):
    asado = _asado_actual(request)
    form = ItemCompraForm(asado=asado)

    if request.method == 'POST':
        if asado is None:
            messages.error(request, 'Primero crea o activa un evento.')
            return redirect('gestionar_evento')
        if request.POST.get('action') != 'agregar_item':
            return HttpResponseBadRequest('Acción no válida.')

        form = ItemCompraForm(request.POST, asado=asado)
        if form.is_valid():
            item = form.save(commit=False)
            item.asado = asado
            item.save()
            messages.success(request, 'Se agregó el artículo a las compras.')
            return _redirigir_modulo('gestionar_compras', asado)

    return render(
        request,
        'asado_app/gestionar_compras.html',
        _contexto_admin(
            asado,
            form=form,
            items=(
                asado.items_compra.filter(activo=True).select_related(
                    'responsable_compra'
                )
                if asado else ()
            ),
            items_inactivos=(
                asado.items_compra.filter(activo=False).select_related(
                    'responsable_compra'
                )
                if asado else ()
            ),
            total_compras=(
                asado.total_compras_estimadas if asado else Decimal('0.00')
            ),
        ),
    )


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def editar_compra(request, pk):
    item = get_object_or_404(
        ItemCompra.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    form = ItemCompraForm(
        request.POST if request.method == 'POST' else None,
        instance=item,
        asado=item.asado,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Se actualizó el artículo.')
        return _redirigir_modulo('gestionar_compras', item.asado)
    return _render_editor(
        request,
        item.asado,
        form,
        'Editar compra',
        'Modifica los detalles y el responsable del artículo.',
        _url_modulo('gestionar_compras', item.asado),
    )


@administrador_requerido
@require_POST
def alternar_estado_compra(request, pk):
    item = get_object_or_404(
        ItemCompra.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    item.activo = not item.activo
    item.save(update_fields=('activo',))
    mensaje = 'La compra está activa nuevamente.' if item.activo else 'La compra quedó inhabilitada.'
    messages.success(request, mensaje)
    return _redirigir_modulo('gestionar_compras', item.asado)


@administrador_requerido
@require_POST
def alternar_compra_realizada(request, pk):
    item = get_object_or_404(
        ItemCompra.objects.select_related('asado').filter(
            asado__activo=True,
            activo=True,
        ),
        pk=pk,
    )
    item.comprado = not item.comprado
    item.save(update_fields=('comprado',))
    messages.success(
        request,
        'Se actualizó el estado de compra de «{}».'.format(item.nombre_item),
    )
    return _redirigir_modulo('gestionar_compras', item.asado)


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def gestionar_tareas(request):
    asado = _asado_actual(request)
    form = TareaForm(asado=asado)

    if request.method == 'POST':
        if asado is None:
            messages.error(request, 'Primero crea o activa un evento.')
            return redirect('gestionar_evento')
        if request.POST.get('action') != 'agregar_tarea':
            return HttpResponseBadRequest('Acción no válida.')

        form = TareaForm(request.POST, asado=asado)
        if form.is_valid():
            tarea = form.save(commit=False)
            tarea.asado = asado
            tarea.save()
            messages.success(request, 'Se agregó la tarea.')
            return _redirigir_modulo('gestionar_tareas', asado)

    return render(
        request,
        'asado_app/gestionar_tareas.html',
        _contexto_admin(
            asado,
            form=form,
            tareas=(
                asado.tareas.filter(activo=True).select_related('asignada_a')
                if asado else ()
            ),
            tareas_inactivas=(
                asado.tareas.filter(activo=False).select_related('asignada_a')
                if asado else ()
            ),
        ),
    )


@administrador_requerido
@require_http_methods(['GET', 'POST'])
def editar_tarea(request, pk):
    tarea = get_object_or_404(
        Tarea.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    form = TareaForm(
        request.POST if request.method == 'POST' else None,
        instance=tarea,
        asado=tarea.asado,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Se actualizaron los datos de la tarea.')
        return _redirigir_modulo('gestionar_tareas', tarea.asado)
    return _render_editor(
        request,
        tarea.asado,
        form,
        'Editar tarea',
        'Actualiza la descripción, responsable o estado.',
        _url_modulo('gestionar_tareas', tarea.asado),
    )


@administrador_requerido
@require_POST
def alternar_estado_tarea(request, pk):
    tarea = get_object_or_404(
        Tarea.objects.select_related('asado').filter(asado__activo=True),
        pk=pk,
    )
    tarea.activo = not tarea.activo
    tarea.save(update_fields=('activo',))
    mensaje = 'La tarea está activa nuevamente.' if tarea.activo else 'La tarea quedó inhabilitada.'
    messages.success(request, mensaje)
    return _redirigir_modulo('gestionar_tareas', tarea.asado)


@require_GET
def vista_invitado(request, token):
    invitado = get_object_or_404(
        Invitado.objects.select_related('asado').filter(
            activo=True,
            asado__activo=True,
        ),
        token_acceso=token,
    )

    return render(
        request,
        'asado_app/invitado_dashboard.html',
        {
            'invitado': invitado,
            'asado': invitado.asado,
            'roles': invitado.roles.filter(
                asado=invitado.asado,
                activo=True,
            ),
            'tareas': invitado.tareas_asignadas.filter(
                asado=invitado.asado,
                activo=True,
            ),
        },
    )
