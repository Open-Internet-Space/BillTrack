from django.db import migrations, models

from estate_app.activity.database import install, uninstall


class Migration(migrations.Migration):
    dependencies = [('estate_app', '0039_mou_and_security_applicability')]

    operations = [
        migrations.RunPython(uninstall, install),
        migrations.AddField(
            model_name='allotment', name='end_basis',
            field=models.CharField(max_length=16, default='fixed', choices=[
                ('fixed', 'Fixed end date'), ('open', 'No fixed end date'), ('work_completion', 'Until work completion'),
            ]),
        ),
        migrations.AlterField(
            model_name='allotment', name='end_date', field=models.DateField(null=True, blank=True),
        ),
        migrations.AddConstraint(
            model_name='allotment',
            constraint=models.CheckConstraint(condition=(
                models.Q(end_basis='fixed', end_date__isnull=False)
                | models.Q(end_basis__in=['open', 'work_completion'], end_date__isnull=True)
            ), name='estate_term_end_basis_date'),
        ),
        migrations.RunPython(install, uninstall),
    ]
