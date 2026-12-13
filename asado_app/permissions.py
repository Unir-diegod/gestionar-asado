from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


ADMIN_GROUP_NAME = 'Administrador'
INVITED_ADMIN_GROUP_NAME = 'invitado_administrador'
APP_ADMIN_GROUP_NAMES = (
    ADMIN_GROUP_NAME,
    INVITED_ADMIN_GROUP_NAME,
)


def usuario_puede_administrar(user):
    return (
        user.is_authenticated
        and user.is_active
        and (
            user.is_superuser
            or user.groups.filter(name__in=APP_ADMIN_GROUP_NAMES).exists()
        )
    )


def administrador_requerido(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if usuario_puede_administrar(user):
            return view_func(request, *args, **kwargs)
        raise PermissionDenied

    return wrapper
