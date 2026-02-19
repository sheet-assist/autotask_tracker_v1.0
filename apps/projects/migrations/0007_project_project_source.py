from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0006_project_hourly_rate'),
    ]

    operations = [
        migrations.AddField(
            model_name='project',
            name='project_source',
            field=models.CharField(
                choices=[('DIRECT', 'Direct'), ('UPWORK', 'Upwork'), ('OTHER', 'Other')],
                default='DIRECT',
                help_text='Where this project originated',
                max_length=20,
            ),
        ),
    ]
