from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Separate from 0014 because Postgres refuses to alter a table that has
    pending updates from the same transaction.
    """

    dependencies = [
        ("sanatorio_allende", "0014_specialty_search"),
    ]

    operations = [
        migrations.AlterField(
            model_name="bestappointmentfound",
            name="id_recurso",
            field=models.IntegerField(),
        ),
        migrations.AlterField(
            model_name="bestappointmentfound",
            name="id_tipo_recurso",
            field=models.IntegerField(),
        ),
        migrations.AlterField(
            model_name="bestappointmentfound",
            name="doctor_name",
            field=models.CharField(max_length=255),
        ),
    ]
