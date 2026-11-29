import secrets
from typing import Any

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from sanatorio_allende.credentials import dni_index, dni_indexes
from sanatorio_allende.fields import EncryptedTextField


class PacienteAllendeQuerySet(models.QuerySet):
    def with_docid(self, docid: str) -> "PacienteAllendeQuerySet":
        """The patients with this DNI (the DNI itself is encrypted, so it goes by its HMAC)"""
        return self.filter(docid_index__in=dni_indexes(docid))


# Logins Allende may reject in a row before the app stops trying with that
# password: more could get the patient's Allende account locked
MAX_LOGIN_REJECTIONS = 3


class PacienteAllende(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=255)
    id_paciente = models.CharField(max_length=255, null=True, blank=True)
    # Allende credentials, encrypted at rest (see credentials.py)
    docid = EncryptedTextField()
    docid_index = models.CharField(max_length=64, db_index=True, editable=False)
    password = EncryptedTextField()
    token = EncryptedTextField(null=True, blank=True)
    id_financiador = models.IntegerField(null=True, blank=True)
    id_plan = models.IntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Logins Allende rejected since the last one it accepted
    login_rejections = models.PositiveSmallIntegerField(default=0)

    objects = PacienteAllendeQuerySet.as_manager()

    @property
    def password_rejected(self) -> bool:
        """Whether the app gave up on the stored password until it is changed"""
        return self.login_rejections > MAX_LOGIN_REJECTIONS

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Keep the HMAC in step with the DNI, unless the DNI wasn't loaded
        if "docid" not in self.get_deferred_fields():
            self.docid_index = dni_index(self.docid)
            update_fields = kwargs.get("update_fields")
            if update_fields is not None and "docid" in update_fields:
                kwargs["update_fields"] = {*update_fields, "docid_index"}
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} - {self.id_paciente}"

    class Meta:
        verbose_name = "Paciente Allende"
        verbose_name_plural = "Pacientes Allende"
        ordering = ["id_paciente"]


class SelectedPatient(models.Model):
    """
    The patient a user's app works on, kept so it is back after a login on
    any device. No row means none is selected; deleting the patient clears it.
    """

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="selected_patient"
    )
    patient = models.ForeignKey(PacienteAllende, on_delete=models.CASCADE)

    def __str__(self) -> str:
        return f"{self.user} - {self.patient}"


class FindAppointment(models.Model):
    """
    What the patient wants an appointment for: one doctor, or any doctor of a
    specialty when no doctor (id_recurso) is given.
    """

    DEFAULT_DESIRED_TIMEFRAME = "anytime"
    DESIRED_TIMEFRAMES = ["1 week", "2 weeks", "3 weeks", "anytime"]

    patient = models.ForeignKey(PacienteAllende, on_delete=models.CASCADE)
    doctor_name = models.CharField(max_length=255, db_index=True, blank=True)
    id_servicio = models.IntegerField()
    servicio = models.CharField(max_length=255)
    id_sucursal = models.IntegerField()
    sucursal = models.CharField(max_length=255)
    id_especialidad = models.IntegerField()
    especialidad = models.CharField(max_length=255)
    id_recurso = models.IntegerField(null=True, blank=True)
    id_tipo_recurso = models.IntegerField(null=True, blank=True)

    id_prestacion = models.IntegerField()
    id_tipo_prestacion = models.IntegerField()
    nombre_tipo_prestacion = models.CharField(max_length=255)

    desired_timeframe = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        default=DEFAULT_DESIRED_TIMEFRAME,
        choices=[(timeframe, timeframe) for timeframe in DESIRED_TIMEFRAMES],
    )
    active = models.BooleanField(default=False)

    @property
    def is_specialty_search(self) -> bool:
        return self.id_recurso is None

    def __str__(self) -> str:
        return f"{self.doctor_name or 'Cualquier profesional'} - {self.especialidad}"

    class Meta:
        verbose_name = "Find Appointment"
        verbose_name_plural = "Find Appointments"
        ordering = ["doctor_name"]


class BestAppointmentFound(models.Model):
    patient = models.ForeignKey(PacienteAllende, on_delete=models.CASCADE)
    appointment_wanted = models.ForeignKey(FindAppointment, on_delete=models.CASCADE)
    datetime = models.DateTimeField()
    not_interested = models.BooleanField(default=False)

    # The doctor the appointment is with. For a specialty search it is whoever
    # had the earliest appointment, so it can differ from one find to the next.
    id_recurso = models.IntegerField()
    id_tipo_recurso = models.IntegerField()
    doctor_name = models.CharField(max_length=255)

    # Secret behind the Reservar button of the push notification. A new one is
    # made whenever the appointment changes, so an old button cannot book a
    # time other than the one it announced. It is dropped once the appointment
    # is booked, so cancelling later does not bring the link back, and it stops
    # working BOOKING_LINK_TTL after it was made, since the link travels in a
    # URL and ends up in logs.
    booking_token = models.CharField(max_length=64, unique=True, null=True, blank=True)
    booking_token_created_at = models.DateTimeField(null=True, blank=True)

    # Fields for appointment confirmation
    duracion_individual = models.IntegerField(null=True, blank=True)
    id_plantilla_turno = models.IntegerField(null=True, blank=True)
    id_item_plantilla = models.IntegerField(null=True, blank=True)

    # Fields for confirmed appointment
    confirmed_id_turno = models.IntegerField(null=True, blank=True)
    confirmed = models.BooleanField(default=False)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    # What to save after renewing or dropping the booking token
    BOOKING_TOKEN_FIELDS = ["booking_token", "booking_token_created_at"]

    def renew_booking_token(self) -> None:
        """Unguessable, so whoever has it is whoever got the notification"""
        self.booking_token = secrets.token_urlsafe(32)
        self.booking_token_created_at = timezone.now()

    def drop_booking_token(self) -> None:
        """The notification's link no longer books this appointment"""
        self.booking_token = None
        self.booking_token_created_at = None

    def __str__(self) -> str:
        return f"{self.doctor_name} - {self.datetime}"

    class Meta:
        # Allow multiple BestAppointmentFound per FindAppointment
        unique_together = [["appointment_wanted", "patient", "datetime"]]


class PushSubscription(models.Model):
    """
    A browser or device where the user turned on web push notifications. The
    endpoint and keys come from the browser's PushManager.subscribe().
    """

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="push_subscriptions"
    )
    endpoint = models.TextField(unique=True)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.user} - {self.endpoint[:40]}"
