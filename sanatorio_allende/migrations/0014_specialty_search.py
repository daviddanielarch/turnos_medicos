from typing import Any

from django.db import migrations, models
from django.db.models import OuterRef, Subquery


def copy_doctor_from_search(apps: Any, schema_editor: Any) -> None:
    """Every appointment found so far comes from a single-doctor search"""
    FindAppointment = apps.get_model("sanatorio_allende", "FindAppointment")
    BestAppointmentFound = apps.get_model("sanatorio_allende", "BestAppointmentFound")
    search = FindAppointment.objects.filter(pk=OuterRef("appointment_wanted_id"))
    BestAppointmentFound.objects.update(
        id_recurso=Subquery(search.values("id_recurso")[:1]),
        id_tipo_recurso=Subquery(search.values("id_tipo_recurso")[:1]),
        doctor_name=Subquery(search.values("doctor_name")[:1]),
    )


class Migration(migrations.Migration):
    """
    A search can target any doctor of a specialty, so the doctor moves from the
    search to each appointment found.
    """

    dependencies = [
        ("sanatorio_allende", "0013_alter_doctor_unique_together_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="findappointment",
            name="doctor_name",
            field=models.CharField(blank=True, db_index=True, max_length=255),
        ),
        migrations.AlterField(
            model_name="findappointment",
            name="id_recurso",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="findappointment",
            name="id_tipo_recurso",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="bestappointmentfound",
            name="id_recurso",
            field=models.IntegerField(null=True),
        ),
        migrations.AddField(
            model_name="bestappointmentfound",
            name="id_tipo_recurso",
            field=models.IntegerField(null=True),
        ),
        migrations.AddField(
            model_name="bestappointmentfound",
            name="doctor_name",
            field=models.CharField(max_length=255, null=True),
        ),
        migrations.RunPython(copy_doctor_from_search, migrations.RunPython.noop),
    ]
