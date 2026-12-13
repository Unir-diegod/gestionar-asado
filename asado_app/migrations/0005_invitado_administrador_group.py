from django.db import migrations


def create_invitado_administrador_group(apps, schema_editor):
    group_model = apps.get_model('auth', 'Group')
    group_model.objects.using(schema_editor.connection.alias).get_or_create(
        name='invitado_administrador'
    )


class Migration(migrations.Migration):

    dependencies = [
        ('asado_app', '0004_rolasado_invitado_roles_and_more'),
    ]

    operations = [
        migrations.RunPython(
            create_invitado_administrador_group,
            migrations.RunPython.noop,
        ),
    ]
