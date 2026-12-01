from django.db import migrations, models

from estate_app.activity.database import install, uninstall


class Migration(migrations.Migration):
    dependencies = [('estate_app', '0036_record_corrections_enabled')]

    operations = [
        migrations.RunPython(uninstall, install),
        migrations.AddField(
            model_name='allotment', name='temporary_until',
            field=models.DateField('Temporary extension end date', null=True, blank=True),
        ),
        migrations.AddField(
            model_name='allotment', name='regularised_on',
            field=models.DateField('Meeting approval date', null=True, blank=True),
        ),
        migrations.RunPython(install, uninstall),
    ]
