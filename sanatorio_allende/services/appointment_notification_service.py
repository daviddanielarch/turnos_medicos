import datetime
from typing import Optional

from django.contrib.auth.models import User

from sanatorio_allende.services.appointment_processor import (
    AppointmentData,
    AppointmentProcessor,
    NotificationType,
)
from sanatorio_allende.services.booking import booking_url
from sanatorio_allende.services.ntfy import reservar_button, send_ntfy
from sanatorio_allende.services.web_push import PushMessage, send_web_push


class AppointmentNotificationService:
    """Service for handling appointment notifications"""

    @classmethod
    def send_appointment_notification(
        cls,
        appointment_data: AppointmentData,
        appointment_datetime: datetime.datetime,
        notification_type: NotificationType,
        ntfy_topic: str = "",
        booking_token: Optional[str] = None,
        user: Optional[User] = None,
    ) -> None:
        """
        Send an appointment update as a web push to the user's browsers and to
        the patient's ntfy.sh topic

        Args:
            appointment_data: Appointment information
            appointment_datetime: The appointment datetime
            notification_type: Type of notification (new, updated, lost)
            ntfy_topic: The patient's ntfy.sh topic; no ntfy message without one
            booking_token: When given, the notifications get a Reservar button
            user: Whose browsers get the web push; none without one
        """
        datetime_str = AppointmentProcessor.format_appointment_datetime(
            appointment_datetime
        )

        if notification_type == NotificationType.NEW:
            title_prefix = "¡Nuevo turno!"
        elif notification_type == NotificationType.UPDATED:
            title_prefix = "Turno actualizado"
        else:
            title_prefix = "Turno perdido"
        title = (
            f"{title_prefix} - {appointment_data.patient_dni} - "
            f"{appointment_data.doctor_name} - {datetime_str}"
        )

        body = (
            f"{appointment_data.doctor_name} - {appointment_data.especialidad_name} "
            f"({appointment_data.tipo_de_turno_name})"
        )

        link = booking_url(booking_token) if booking_token else None

        if user is not None:
            sent = send_web_push(user, PushMessage(title, body, booking_url=link))
            print(f"Web push sent to {sent} device(s)")

        if ntfy_topic:
            ntfy_result = send_ntfy(
                ntfy_topic,
                title,
                body,
                actions=[reservar_button(link)] if link else None,
            )
            print(
                "ntfy notification sent"
                if ntfy_result.success
                else f"ntfy notification failed: {ntfy_result.error}"
            )
