from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import OrganizadorLoginForm

urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(
            authentication_form=OrganizadorLoginForm,
            template_name='asado_app/login.html',
        ),
        name='login',
    ),
    path(
        'logout/',
        auth_views.LogoutView.as_view(next_page='login'),
        name='logout',
    ),
    path('panel/', views.panel_admin, name='panel_admin'),
    path('panel/evento/', views.gestionar_evento, name='gestionar_evento'),
    path('panel/evento/nuevo/', views.crear_evento, name='crear_evento'),
    path('panel/evento/<int:pk>/editar/', views.editar_evento, name='editar_evento'),
    path(
        'panel/evento/<int:pk>/estado/',
        views.alternar_estado_evento,
        name='alternar_estado_evento',
    ),
    path('panel/roles/', views.gestionar_roles, name='gestionar_roles'),
    path(
        'panel/roles/<int:pk>/editar/',
        views.editar_rol,
        name='editar_rol',
    ),
    path(
        'panel/roles/<int:pk>/estado/',
        views.alternar_estado_rol,
        name='alternar_estado_rol',
    ),
    path('panel/invitados/', views.gestionar_invitados, name='gestionar_invitados'),
    path(
        'panel/invitados/<int:pk>/editar/',
        views.editar_invitado,
        name='editar_invitado',
    ),
    path(
        'panel/invitados/<int:pk>/estado/',
        views.alternar_estado_invitado,
        name='alternar_estado_invitado',
    ),
    path('panel/compras/', views.gestionar_compras, name='gestionar_compras'),
    path(
        'panel/compras/<int:pk>/editar/',
        views.editar_compra,
        name='editar_compra',
    ),
    path(
        'panel/compras/<int:pk>/estado/',
        views.alternar_estado_compra,
        name='alternar_estado_compra',
    ),
    path(
        'panel/compras/<int:pk>/comprado/',
        views.alternar_compra_realizada,
        name='alternar_compra_realizada',
    ),
    path('panel/tareas/', views.gestionar_tareas, name='gestionar_tareas'),
    path(
        'panel/tareas/<int:pk>/editar/',
        views.editar_tarea,
        name='editar_tarea',
    ),
    path(
        'panel/tareas/<int:pk>/estado/',
        views.alternar_estado_tarea,
        name='alternar_estado_tarea',
    ),
    path('invitado/<uuid:token>/', views.vista_invitado, name='vista_invitado'),
]
