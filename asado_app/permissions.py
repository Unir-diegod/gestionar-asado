from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


ADMIN_GROUP_NAME = 'Administrador'


def administrador_requerido(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not user.is_active:
            raise PermissionDenied
        if user.is_superuser or user.groups.filter(
            name=ADMIN_GROUP_NAME
        ).exists():
            return view_func(request, *args, **kwargs)
        raise PermissionDenied

    return wrapper
