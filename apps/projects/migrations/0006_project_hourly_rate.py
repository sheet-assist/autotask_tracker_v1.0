from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0005_projectassignment_alter_project_assigned_freelancers'),
    ]

    operations = [
        migrations.AddField(
            model_name='project',
            name='hourly_rate',
            field=models.DecimalField(blank=True, decimal_places=2, help_text='Project hourly rate override (USD)', max_digits=10, null=True),
        ),
    ]
