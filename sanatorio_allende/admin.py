from django import forms
from django.contrib import admin

from .models import (
    BestAppointmentFound,
    FindAppointment,
    PacienteAllende,
)


class FindAppointmentAdminForm(forms.ModelForm):
    class Meta:
        model = FindAppointment
        fields = "__all__"

    class Media:
        js = ("admin/js/find_appointment_filter.js",)


@admin.register(FindAppointment)
class FindAppointmentAdmin(admin.ModelAdmin):
    form = FindAppointmentAdminForm
    list_display = ["doctor_name", "especialidad", "nombre_tipo_prestacion", "active"]
    list_filter = ["doctor_name", "especialidad", "nombre_tipo_prestacion", "active"]
    search_fields = ["doctor_name", "especialidad"]
    list_editable = ["active"]


@admin.register(BestAppointmentFound)
class BestAppointmentFoundAdmin(admin.ModelAdmin):
    list_display = ["appointment_wanted", "doctor_name", "datetime"]
    list_filter = ["appointment_wanted", "datetime"]
    search_fields = ["appointment_wanted"]


@admin.register(PacienteAllende)
class PacienteAllendeAdmin(admin.ModelAdmin):
    list_display = ["name", "id_paciente", "id_financiador", "id_plan"]
    list_filter = ["id_paciente", "id_financiador", "id_plan"]
    search_fields = ["id_paciente", "name"]
    # The Allende credentials are never shown, not even to an admin
    exclude = ["docid", "docid_index", "password", "token"]
