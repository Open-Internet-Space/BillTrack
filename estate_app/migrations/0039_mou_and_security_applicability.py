from django.db import migrations, models

from estate_app.activity.database import install, uninstall


class Migration(migrations.Migration):
    dependencies = [('estate_app', '0038_due_tolerance')]

    operations = [
        migrations.RunPython(uninstall, install),
        migrations.AddField(
            model_name='allotment', name='agreement_basis',
            field=models.CharField(max_length=8, default='order', choices=[
                ('order', 'Allotment or extension order'), ('mou', 'MoU or go-ahead'),
            ]),
        ),
        migrations.AddField(
            model_name='allotment', name='security_not_applicable',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='allotment', name='security_exemption_reference',
            field=models.CharField(max_length=250, blank=True),
        ),
        migrations.RunPython(install, uninstall),
    ]
