from django.db import migrations, models

from estate_app.activity.database import install, uninstall


class Migration(migrations.Migration):
    dependencies = [('estate_app', '0034_allotment_compliance')]
    operations = [
        migrations.RunPython(uninstall, install),
        migrations.AddField(
            model_name='allotmentrequirement',
            name='condition_title',
            field=models.CharField('Requirement title', max_length=150, blank=True),
        ),
        migrations.AlterField(
            model_name='allotmentrequirement',
            name='unresolved_issue',
            field=models.TextField('Compliance shortfall', blank=True,
                help_text='Describe the shortfall. Clear this field after the issue has been resolved.'),
        ),
        migrations.RunPython(install, uninstall),
    ]
