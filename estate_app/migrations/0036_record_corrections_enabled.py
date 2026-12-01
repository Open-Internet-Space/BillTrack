from django.db import migrations, models

from estate_app.activity.database import install, uninstall


class Migration(migrations.Migration):
    dependencies = [('estate_app', '0035_requirement_details')]

    operations = [
        migrations.RunPython(uninstall, install),
        migrations.AddField(
            model_name='systemsettings',
            name='record_corrections_enabled',
            field=models.BooleanField(
                default=True,
                verbose_name='Allow corrections to saved records',
                help_text='Allow authorized staff to correct saved business records and exception evidence with a written reason.',
            ),
        ),
        migrations.RunPython(install, uninstall),
    ]
