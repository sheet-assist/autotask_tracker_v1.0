from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('timetracker', '0003_alter_timeentry_billable_amount'),
    ]

    operations = [
        migrations.AddField(
            model_name='timeentry',
            name='is_active',
            field=models.BooleanField(default=True, help_text='Soft delete flag for time entries'),
        ),
    ]
