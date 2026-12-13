<div align="center">

# 🔥 Gestión del Asado

### La organización también merece su buen punto de cocción.

Aplicación web en Django para planear eventos, invitar a la gente, repartir cuotas,
coordinar compras y saber quién lleva qué.

**Django Templates · PostgreSQL · Bootstrap 5 · Español**

</div>

---

## La mesa está servida

- **Panel del organizador:** acceso privado, resumen del evento y navegación por módulos.
- **Varios eventos:** crea eventos, selecciona cuál administrar y conserva el historial.
- **Invitados y cuotas:** administra contactos y pagos, reparte el presupuesto y comparte enlaces únicos.
- **Roles del asado:** crea responsabilidades por evento, como cocinero o repartidor de bebidas, y asigna varios roles a cada invitado.
- **Vista del invitado:** consulta la información del evento, sus roles y sus tareas desde un enlace UUID, sin crear una cuenta ni iniciar sesión.
- **Compras:** estima cantidades y costos, asigna responsables y marca artículos comprados.
- **Tareas:** asigna responsabilidades y sigue su estado.
- **Baja lógica:** inhabilita y reactiva registros sin borrar sus datos. Los invitados inactivos no pueden usar su enlace.
- **Interfaz adaptable:** Django Templates con Bootstrap 5 y navegación para móviles.

## Roles y acceso

- **Administrador:** las rutas de gestión requieren autenticación y pertenecer al grupo Django `Administrador`. Los superusuarios tienen acceso automáticamente. La migración de roles crea el grupo; un superusuario puede asignar otros usuarios a este grupo desde `/admin/auth/user/`.
- **Gestor con Django Admin:** el grupo `invitado_administrador` permite iniciar sesión en la app y administrar sus módulos. Para entrar también a `/admin/`, el usuario debe tener `is_staff=True`. Allí puede gestionar los modelos de `asado_app`, pero no administrar usuarios/grupos ni borrar registros.
- **Invitado:** no es una cuenta Django ni necesita sesión. El enlace UUID identifica a un solo invitado y da acceso de solo lectura a la información del evento, sus propios roles y sus tareas. Las solicitudes `POST` al enlace se rechazan.
- **Roles del asado:** son responsabilidades configurables por evento. Un invitado puede tener varios; se administran desde el panel y se muestran en su vista privada.

La migración crea los grupos `Administrador` e `invitado_administrador`. Un superusuario puede asignar el segundo grupo y activar `is_staff` desde `/admin/auth/user/`. El grupo no recibe permisos para editar usuarios ni grupos de Django.

## Tecnologías

- Python 3.12 o superior
- Django 6.1
- PostgreSQL y `psycopg[binary]`
- `python-dotenv`
- Bootstrap 5 vía CDN

## Puesta en marcha en Windows

### 1. Preparar PostgreSQL

Crea una base de datos vacía, por ejemplo `gestion_asado`, y ten a mano el usuario,
la contraseña y el host de PostgreSQL. Django crea y actualiza las tablas mediante
migraciones; no ejecutes manualmente el SQL de las tablas de la aplicación.

### 2. Crear el entorno e instalar dependencias

Desde la carpeta del proyecto, en PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si PowerShell bloquea la activación del entorno, puedes invocar directamente
`.\.venv\Scripts\python.exe` en los comandos siguientes.

### 3. Configurar el entorno local

```powershell
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copia el valor generado en `DJANGO_SECRET_KEY` dentro de `.env` y completa las
variables `POSTGRES_*` con la configuración de tu base de datos. El `.env` real
está excluido de Git; **no lo publiques ni compartas sus valores**.

### 4. Crear tablas y usuario organizador

```powershell
python manage.py migrate
python manage.py createsuperuser
```

El usuario creado sirve para iniciar sesión como organizador. El administrador
integrado de Django también está disponible, pero no es el panel principal de la app.

### 5. Iniciar la aplicación

```powershell
python manage.py runserver
```

Abre estas rutas en el navegador:

| Ruta | Uso |
| --- | --- |
| `http://127.0.0.1:8000/login/` | Inicio de sesión del organizador |
| `http://127.0.0.1:8000/panel/` | Dashboard y módulos de gestión |
| `http://127.0.0.1:8000/panel/evento/` | Crear, editar y administrar eventos |
| `http://127.0.0.1:8000/panel/roles/` | Crear responsabilidades y asignarlas a invitados |
| `http://127.0.0.1:8000/admin/` | Administración de Django |
| `/invitado/<token-uuid>/` | Vista privada del invitado, usando el enlace que genera la app |

## Comprobaciones

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test asado_app
```

Las pruebas usan la base de datos de pruebas de Django. El usuario de PostgreSQL
debe tener permisos para crearla y eliminarla durante la ejecución de la suite.

## Estructura del proyecto

```text
config/                 Configuración y rutas principales de Django
asado_app/
  migrations/           Historial del esquema de base de datos
  templates/asado_app/  Plantillas HTML y módulos de la interfaz
  forms.py              Formularios Bootstrap
  models.py             Eventos, invitados, compras y tareas
  permissions.py        Autorización del grupo administrador
  tests.py              Pruebas de modelos, vistas y CRUD
  urls.py               Rutas de la aplicación
  views.py              Dashboard, módulos y vista de invitado
manage.py
requirements.txt
```

## Cuidado de datos y despliegue

- Mantén `.env` fuera del control de versiones; usa `.env.example` solo como plantilla.
- Genera una `DJANGO_SECRET_KEY` aleatoria y privada para cada entorno.
- En producción configura `DJANGO_DEBUG=False`, hosts explícitos en
  `DJANGO_ALLOWED_HOSTS`, HTTPS y una base de datos con credenciales de mínimo privilegio.
- Haz copias de seguridad de PostgreSQL antes de aplicar cambios de esquema.
- Aplica los cambios de estructura con `python manage.py migrate`.
- Los enlaces UUID son privados: compártelos solo con el invitado correspondiente.
- Bootstrap se carga desde CDN, por lo que la interfaz requiere conexión a Internet
  para descargar sus recursos.
