import secrets
from datetime import datetime
from typing import List, Optional

from django.utils import timezone

from sanatorio_allende.allende_api import AllendeDoctor
from sanatorio_allende.models import (
    BestAppointmentFound,
    FindAppointment,
    PacienteAllende,
)


class BestAppointmentRepository:
    """Service for handling BestAppointmentFound database operations"""

    @classmethod
    def get_current_best_appointment(
        cls, appointment_wanted: FindAppointment, patient: PacienteAllende
    ) -> Optional[BestAppointmentFound]:
        """
        Get the current best appointment (not marked as not_interested) for a specific appointment wanted and patient

        Args:
            appointment_wanted: The FindAppointment object
            patient: The PacienteAllende object

        Returns:
            BestAppointmentFound object if exists, None otherwise
        """
        try:
            return BestAppointmentFound.objects.get(
                appointment_wanted=appointment_wanted,
                patient=patient,
                not_interested=False,
            )
        except BestAppointmentFound.DoesNotExist:
            return None

    @classmethod
    def get_all_appointments(
        cls, appointment_wanted: FindAppointment, patient: PacienteAllende
    ) -> List[BestAppointmentFound]:
        """
        Get all appointments for a specific appointment wanted and patient

        Args:
            appointment_wanted: The FindAppointment object
            patient: The PacienteAllende object

        Returns:
            List of BestAppointmentFound objects
        """
        return list(
            BestAppointmentFound.objects.filter(
                appointment_wanted=appointment_wanted, patient=patient
            ).order_by("datetime")
        )

    @classmethod
    def get_not_interested_appointments(
        cls, appointment_wanted: FindAppointment, patient: PacienteAllende
    ) -> List[BestAppointmentFound]:
        """
        Get all not_interested appointments for a specific appointment wanted and patient

        Args:
            appointment_wanted: The FindAppointment object
            patient: The PacienteAllende object

        Returns:
            List of BestAppointmentFound objects with not_interested=True
        """
        return list(
            BestAppointmentFound.objects.filter(
                appointment_wanted=appointment_wanted,
                patient=patient,
                not_interested=True,
            ).order_by("datetime")
        )

    @classmethod
    def create_best_appointment(
        cls,
        appointment_wanted: FindAppointment,
        patient: PacienteAllende,
        appointment_datetime: datetime,
        doctor: AllendeDoctor,
        not_interested: bool = False,
        duracion_individual: Optional[int] = None,
        id_plantilla_turno: Optional[int] = None,
        id_item_plantilla: Optional[int] = None,
    ) -> BestAppointmentFound:
        """
        Create a new BestAppointmentFound record

        Args:
            appointment_wanted: The FindAppointment object
            patient: The PacienteAllende object
            appointment_datetime: The appointment datetime
            doctor: The doctor the appointment is with
            not_interested: Whether the patient is not interested in this appointment
            duracion_individual: Duration of the individual appointment
            id_plantilla_turno: ID of the appointment template
            id_item_plantilla: ID of the template item

        Returns:
            Created BestAppointmentFound object
        """
        return BestAppointmentFound.objects.create(
            appointment_wanted=appointment_wanted,
            datetime=appointment_datetime,
            patient=patient,
            id_recurso=doctor.id_recurso,
            id_tipo_recurso=doctor.id_tipo_recurso,
            doctor_name=doctor.name,
            not_interested=not_interested,
            duracion_individual=duracion_individual,
            id_plantilla_turno=id_plantilla_turno,
            id_item_plantilla=id_item_plantilla,
            booking_token=new_booking_token(),
        )

    @classmethod
    def update_best_appointment(
        cls,
        best_appointment: BestAppointmentFound,
        new_datetime: datetime,
        doctor: AllendeDoctor,
        duracion_individual: Optional[int] = None,
        id_plantilla_turno: Optional[int] = None,
        id_item_plantilla: Optional[int] = None,
    ) -> BestAppointmentFound:
        """
        Update an existing BestAppointmentFound record with new datetime and additional data

        Args:
            best_appointment: The BestAppointmentFound object to update
            new_datetime: The new appointment datetime
            doctor: The doctor the new appointment is with
            duracion_individual: Duration of the individual appointment
            id_plantilla_turno: ID of the appointment template
            id_item_plantilla: ID of the template item

        Returns:
            Updated BestAppointmentFound object
        """
        best_appointment.datetime = new_datetime
        best_appointment.booking_token = new_booking_token()
        best_appointment.id_recurso = doctor.id_recurso
        best_appointment.id_tipo_recurso = doctor.id_tipo_recurso
        best_appointment.doctor_name = doctor.name
        if duracion_individual is not None:
            best_appointment.duracion_individual = duracion_individual
        if id_plantilla_turno is not None:
            best_appointment.id_plantilla_turno = id_plantilla_turno
        if id_item_plantilla is not None:
            best_appointment.id_item_plantilla = id_item_plantilla
        best_appointment.save(
            update_fields=[
                "datetime",
                "id_recurso",
                "id_tipo_recurso",
                "doctor_name",
                "duracion_individual",
                "id_plantilla_turno",
                "id_item_plantilla",
                "booking_token",
            ]
        )
        return best_appointment

    @classmethod
    def delete_previous_appointments(
        cls, best_appointment: BestAppointmentFound
    ) -> None:
        """
        Delete a BestAppointmentFound record

        Args:
            best_appointment: The BestAppointmentFound object to delete
        """
        BestAppointmentFound.objects.filter(
            appointment_wanted=best_appointment.appointment_wanted,
            patient=best_appointment.patient,
            datetime__lte=best_appointment.datetime,
        ).delete()


def new_booking_token() -> str:
    """Unguessable, so whoever has it is whoever got the notification"""
    return secrets.token_urlsafe(32)
