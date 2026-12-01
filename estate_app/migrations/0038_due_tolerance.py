from django.core.validators import MaxValueValidator
from django.db import migrations, models

from estate_app.activity.database import install, uninstall


class Migration(migrations.Migration):
    dependencies = [('estate_app', '0037_temporary_extensions')]

    operations = [
        migrations.RunPython(uninstall, install),
        migrations.AddField(
            model_name='tenant', name='due_tolerance_days',
            field=models.PositiveSmallIntegerField(
                'Due tolerance (calendar days)', default=50, validators=[MaxValueValidator(69)],
                help_text='Flag a warning once a bill passes this many days overdue.',
            ),
        ),
        migrations.RunPython(install, uninstall),
    ]
