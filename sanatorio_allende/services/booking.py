from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

import requests
from django.conf import settings
from django.utils import timezone

from sanatorio_allende.allende_api import UnauthorizedException
from sanatorio_allende.models import BestAppointmentFound
from sanatorio_allende.services.patient_allende import PatientAllende


class BookingFailure(Enum):
    ALREADY_CONFIRMED = "already_confirmed"
    # The notification's link is too old, or its appointment passed or was dismissed
    LINK_EXPIRED = "link_expired"
    # Allende answered but gave no appointment id, e.g. the slot was taken
    REJECTED = "rejected"
    UNAUTHORIZED = "unauthorized"
    NETWORK = "network"


@dataclass(frozen=True)
class BookingResult:
    failure: Optional[BookingFailure] = None
    # Allende's own explanation, when it gave one
    detail: str = ""

    @property
    def success(self) -> bool:
        return self.failure is None


def booking_url(booking_token: str) -> str:
    """
    The link behind a notification's Reservar button. Calling it books the
    appointment, so the unguessable token in it is the only credential.
    """
    return f"{settings.BACKEND_PUBLIC_URL}/api/appointment/book/{booking_token}/"


def book_from_link(appointment: BestAppointmentFound) -> BookingResult:
    """Book from a notification's link, while what it announced still holds"""
    if not _link_is_live(appointment, timezone.now()):
        return BookingResult(BookingFailure.LINK_EXPIRED)
    return book(appointment)


def _link_is_live(appointment: BestAppointmentFound, now: datetime) -> bool:
    created_at = appointment.booking_token_created_at
    return (
        created_at is not None
        and now - created_at < settings.BOOKING_LINK_TTL
        and appointment.datetime > now
        and not appointment.not_interested
    )


def book(appointment: BestAppointmentFound) -> BookingResult:
    """Book a found appointment at Allende and mark it confirmed"""
    if appointment.confirmed:
        return BookingResult(BookingFailure.ALREADY_CONFIRMED)

    try:
        result = PatientAllende(appointment.patient).book_appointment(
            _booking_request(appointment)
        )
    except UnauthorizedException:
        return BookingResult(BookingFailure.UNAUTHORIZED)
    except requests.RequestException as e:
        return BookingResult(BookingFailure.NETWORK, str(e))

    if result.id_turno is None:
        print(result.data)
        return BookingResult(
            BookingFailure.REJECTED, str((result.data or {}).get("Message") or "")
        )

    appointment.confirmed_id_turno = result.id_turno
    appointment.confirmed = True
    appointment.confirmed_at = timezone.now()
    # Booked, so the notification's link has done its job
    appointment.drop_booking_token()
    appointment.save(
        update_fields=[
            "confirmed_id_turno",
            "confirmed",
            "confirmed_at",
            *BestAppointmentFound.BOOKING_TOKEN_FIELDS,
        ]
    )
    return BookingResult()


def _booking_request(appointment: BestAppointmentFound) -> dict:
    patient = appointment.patient
    wanted = appointment.appointment_wanted
    assert isinstance(patient.id_paciente, str)
    assert isinstance(patient.id_financiador, int)
    assert isinstance(patient.id_plan, int)
    starts_at = timezone.localtime(appointment.datetime)
    return {
        "CriterioBusquedaDto": {
            "IdPaciente": int(patient.id_paciente),
            "IdServicio": wanted.id_servicio,
            "IdSucursal": wanted.id_sucursal,
            "IdRecurso": appointment.id_recurso,
            "IdEspecialidad": wanted.id_especialidad,
            "ControlarEdad": False,
            "IdTipoDeTurno": wanted.id_tipo_prestacion,
            "IdFinanciador": int(patient.id_financiador),
            "IdTipoRecurso": appointment.id_tipo_recurso,
            "IdPlan": int(patient.id_plan),
            "Prestaciones": [
                {
                    "IdPrestacion": wanted.id_prestacion,
                    "IdItemSolicitudEstudios": 0,
                }
            ],
        },
        "TurnoElegidoDto": {
            "Fecha": starts_at.strftime("%Y-%m-%dT00:00:00"),
            "Hora": starts_at.strftime("%H:%M"),
            "IdItemDePlantilla": appointment.id_item_plantilla,
            "IdPlantillaTurno": appointment.id_plantilla_turno,
            "IdSucursal": wanted.id_sucursal,
            "DuracionIndividual": appointment.duracion_individual,
            "RequisitoAdministrativoAlOtorgar": "DNI\nCredencial Financiador\n AUTORIZACION: Con autorización online",
        },
        "Observaciones": None,
    }
