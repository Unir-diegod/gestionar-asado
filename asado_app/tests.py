from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Asado, Invitado, ItemCompra, Tarea


class AsadoModelTests(TestCase):
    def setUp(self):
        self.asado = Asado.objects.create(
            titulo='Asado de prueba',
            fecha_evento=timezone.now(),
            lugar='Bogotá',
            presupuesto_objetivo=Decimal('100.00'),
        )

    def test_totals_include_planned_purchases_and_paid_quotas(self):
        invitado = Invitado.objects.create(
            asado=self.asado,
            nombre='Ana',
            cuota_asignada=Decimal('50.00'),
            cuota_pagada=True,
        )
        Invitado.objects.create(
            asado=self.asado,
            nombre='Luis',
            cuota_asignada=Decimal('50.00'),
        )
        ItemCompra.objects.create(
            asado=self.asado,
            nombre_item='Carne',
            cantidad=Decimal('2.00'),
            unidad='kg',
            precio_unitario_estimado=Decimal('30.00'),
        )

        self.assertEqual(self.asado.total_compras_estimadas, Decimal('60.0000'))
        self.assertEqual(self.asado.total_recaudado, Decimal('50.00'))
        self.assertIsNotNone(invitado.fecha_pago)

    def test_unmarking_payment_clears_payment_date(self):
        invitado = Invitado.objects.create(
            asado=self.asado,
            nombre='Ana',
            cuota_pagada=True,
        )
        invitado.cuota_pagada = False
        invitado.save()

        self.assertIsNone(invitado.fecha_pago)


class GuestViewTests(TestCase):
    def setUp(self):
        self.asado = Asado.objects.create(
            titulo='Asado de prueba',
            fecha_evento=timezone.now(),
            lugar='Bogotá',
            presupuesto_objetivo=Decimal('100.00'),
        )
        self.invitado = Invitado.objects.create(
            asado=self.asado,
            nombre='Ana',
        )
        self.tarea = Tarea.objects.create(
            asado=self.asado,
            titulo='Llevar hielo',
            asignada_a=self.invitado,
        )

    def test_guest_page_is_public_and_can_toggle_own_task(self):
        url = reverse('vista_invitado', args=(self.invitado.token_acceso,))

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        response = self.client.post(url, {'tarea_id': self.tarea.pk})
        self.assertEqual(response.status_code, 302)
        self.tarea.refresh_from_db()
        self.assertEqual(self.tarea.estado, Tarea.Estado.COMPLETADA)

    def test_admin_panel_requires_authentication(self):
        response = self.client.get(reverse('panel_admin'))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])

    def test_project_login_page_uses_branded_template_and_redirects(self):
        get_user_model().objects.create_user(
            username='organizador',
            password='test-password',
        )

        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Iniciar sesión en tu asado')

        response = self.client.post(
            reverse('login'),
            {
                'username': 'organizador',
                'password': 'test-password',
                'next': reverse('panel_admin'),
            },
        )
        self.assertRedirects(
            response,
            reverse('panel_admin'),
            fetch_redirect_response=False,
        )
        self.assertEqual(self.client.get(reverse('panel_admin')).status_code, 200)

    def test_home_redirects_to_application_panel(self):
        response = self.client.get('/')

        self.assertRedirects(
            response,
            reverse('panel_admin'),
            fetch_redirect_response=False,
        )

    def test_authenticated_admin_panel_renders(self):
        user = get_user_model().objects.create_user(
            username='organizador',
            password='test-password',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('panel_admin'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Módulos de gestión')

    def test_management_modules_have_separate_pages(self):
        user = get_user_model().objects.create_user(
            username='organizador',
            password='test-password',
        )
        self.client.force_login(user)

        for route_name in (
            'gestionar_evento',
            'gestionar_invitados',
            'gestionar_compras',
            'gestionar_tareas',
        ):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)

    def test_admin_recalculates_shares_and_distributes_remaining_cent(self):
        self.asado.presupuesto_objetivo = Decimal('100.01')
        self.asado.save()
        Invitado.objects.create(asado=self.asado, nombre='Luis')
        user = get_user_model().objects.create_user(
            username='organizador',
            password='test-password',
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse('gestionar_invitados'),
            {'action': 'recalcular_cuotas'},
        )

        self.assertEqual(response.status_code, 302)
        shares = list(
            self.asado.invitados.order_by('cuota_asignada').values_list(
                'cuota_asignada',
                flat=True,
            )
        )
        self.assertEqual(shares, [Decimal('50.00'), Decimal('50.01')])

    def test_guest_cannot_change_another_guests_task(self):
        other_guest = Invitado.objects.create(
            asado=self.asado,
            nombre='Luis',
        )
        other_task = Tarea.objects.create(
            asado=self.asado,
            titulo='Otra tarea',
            asignada_a=other_guest,
        )

        response = self.client.post(
            reverse('vista_invitado', args=(self.invitado.token_acceso,)),
            {'tarea_id': other_task.pk},
        )

        self.assertEqual(response.status_code, 404)
        other_task.refresh_from_db()
        self.assertEqual(other_task.estado, Tarea.Estado.PENDIENTE)


class ManagementCrudTests(TestCase):
    def setUp(self):
        self.asado = Asado.objects.create(
            titulo='Asado CRUD',
            fecha_evento=timezone.now(),
            lugar='Bogotá',
            presupuesto_objetivo=Decimal('120.00'),
        )
        user = get_user_model().objects.create_user(
            username='organizador',
            password='test-password',
        )
        self.client.force_login(user)
        self.query = '?asado={}'.format(self.asado.pk)

    def test_event_can_be_created_edited_and_soft_deactivated(self):
        response = self.client.post(
            reverse('crear_evento'),
            {
                'titulo': 'Asado nuevo',
                'fecha_evento': '2030-07-14T12:30',
                'lugar': 'Medellín',
                'presupuesto_objetivo': '250.00',
                'notas': '',
            },
        )
        self.assertRedirects(
            response,
            reverse('gestionar_evento'),
            fetch_redirect_response=False,
        )
        evento = Asado.objects.get(titulo='Asado nuevo')

        response = self.client.post(
            reverse('editar_evento', args=(evento.pk,)),
            {
                'titulo': 'Asado actualizado',
                'fecha_evento': '2030-07-15T12:30',
                'lugar': 'Cali',
                'presupuesto_objetivo': '300.00',
                'notas': 'Actualizado',
            },
        )
        self.assertEqual(response.status_code, 302)
        evento.refresh_from_db()
        self.assertEqual(evento.titulo, 'Asado actualizado')

        self.client.post(reverse('alternar_estado_evento', args=(evento.pk,)))
        evento.refresh_from_db()
        self.assertFalse(evento.activo)
        response = self.client.get(reverse('gestionar_evento'))
        self.assertContains(response, 'Asado actualizado')
        self.assertContains(response, 'Inhabilitado')

    def test_guest_can_be_created_edited_and_soft_deactivated(self):
        response = self.client.post(
            reverse('gestionar_invitados') + self.query,
            {
                'action': 'agregar_invitado',
                'nombre': 'Ana',
                'telefono': '3001234567',
                'cuota_asignada': '40.00',
            },
        )
        self.assertEqual(response.status_code, 302)
        invitado = Invitado.objects.get(nombre='Ana')

        response = self.client.post(
            reverse('editar_invitado', args=(invitado.pk,)),
            {
                'nombre': 'Ana María',
                'telefono': '3001234567',
                'cuota_asignada': '45.00',
            },
        )
        self.assertEqual(response.status_code, 302)
        invitado.refresh_from_db()
        self.assertEqual(invitado.nombre, 'Ana María')

        self.client.post(
            reverse('alternar_estado_invitado', args=(invitado.pk,))
        )
        invitado.refresh_from_db()
        self.assertFalse(invitado.activo)
        self.assertTrue(
            Invitado.objects.filter(pk=invitado.pk).exists(),
        )
        guest_response = self.client.get(
            reverse('vista_invitado', args=(invitado.token_acceso,))
        )
        self.assertEqual(guest_response.status_code, 404)
        response = self.client.get(reverse('gestionar_invitados') + self.query)
        self.assertContains(response, 'Invitados inhabilitados')

    def test_purchase_and_task_can_be_created_edited_and_deactivated(self):
        response = self.client.post(
            reverse('gestionar_compras') + self.query,
            {
                'action': 'agregar_item',
                'nombre_item': 'Carne',
                'cantidad': '2.00',
                'unidad': 'kg',
                'precio_unitario_estimado': '35.00',
                'responsable_compra': '',
            },
        )
        self.assertEqual(response.status_code, 302)
        item = ItemCompra.objects.get(nombre_item='Carne')

        response = self.client.post(
            reverse('editar_compra', args=(item.pk,)),
            {
                'nombre_item': 'Carne premium',
                'cantidad': '2.00',
                'unidad': 'kg',
                'precio_unitario_estimado': '40.00',
                'responsable_compra': '',
            },
        )
        self.assertEqual(response.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.nombre_item, 'Carne premium')

        response = self.client.post(
            reverse('gestionar_tareas') + self.query,
            {
                'action': 'agregar_tarea',
                'titulo': 'Llevar bebidas',
                'descripcion': '',
                'asignada_a': '',
                'estado': Tarea.Estado.PENDIENTE,
            },
        )
        self.assertEqual(response.status_code, 302)
        tarea = Tarea.objects.get(titulo='Llevar bebidas')

        response = self.client.post(
            reverse('editar_tarea', args=(tarea.pk,)),
            {
                'titulo': 'Comprar bebidas',
                'descripcion': 'Para todos',
                'asignada_a': '',
                'estado': Tarea.Estado.EN_PROGRESO,
            },
        )
        self.assertEqual(response.status_code, 302)
        tarea.refresh_from_db()
        self.assertEqual(tarea.titulo, 'Comprar bebidas')
        self.assertEqual(tarea.estado, Tarea.Estado.EN_PROGRESO)

        self.client.post(reverse('alternar_estado_compra', args=(item.pk,)))
        self.client.post(reverse('alternar_estado_tarea', args=(tarea.pk,)))
        item.refresh_from_db()
        tarea.refresh_from_db()
        self.assertFalse(item.activo)
        self.assertFalse(tarea.activo)
        self.assertEqual(self.asado.total_compras_estimadas, Decimal('0.00'))
        response = self.client.get(reverse('gestionar_compras') + self.query)
        self.assertContains(response, 'Compras inhabilitadas')
        response = self.client.get(reverse('gestionar_tareas') + self.query)
        self.assertContains(response, 'Tareas inhabilitadas')
