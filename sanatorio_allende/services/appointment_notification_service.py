import datetime
from typing import Optional

from django.contrib.auth.models import User
from django.utils import timezone

from sanatorio_allende.services.appointment_processor import (
    AppointmentData,
    NotificationType,
)
from sanatorio_allende.services.booking import booking_url
from sanatorio_allende.services.notification_text import appointment_when, prettify
from sanatorio_allende.services.web_push import PushMessage, send_web_push


class AppointmentNotificationService:
    """Service for handling appointment notifications"""

    @classmethod
    def send_appointment_notification(
        cls,
        appointment_data: AppointmentData,
        appointment_datetime: datetime.datetime,
        notification_type: NotificationType,
        booking_token: Optional[str] = None,
        user: Optional[User] = None,
    ) -> None:
        """
        Send an appointment update as a web push to the user's browsers

        Args:
            appointment_data: Appointment information
            appointment_datetime: The appointment datetime
            notification_type: Type of notification (new, updated, lost)
            booking_token: When given, the notification gets a Reservar button
            user: Whose browsers get the web push; none without one
        """
        if notification_type == NotificationType.NEW:
            title_prefix = "¡Nuevo turno!"
        elif notification_type == NotificationType.UPDATED:
            title_prefix = "Turno actualizado"
        else:
            title_prefix = "Turno perdido"
        # Day and time first: phones cut long titles at the end
        title = (
            f"{title_prefix} {appointment_when(appointment_datetime, timezone.now())}"
        )

        body = " · ".join(
            [
                prettify(appointment_data.doctor_name),
                prettify(appointment_data.especialidad_name),
                prettify(appointment_data.tipo_de_turno_name),
                f"para {prettify(appointment_data.patient_name)}",
            ]
        )

        link = booking_url(booking_token) if booking_token else None

        if user is not None:
            sent = send_web_push(user, PushMessage(title, body, booking_url=link))
            print(f"Web push sent to {sent} device(s)")
