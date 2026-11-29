import datetime
from typing import Optional

from sanatorio_allende.services.appointment_processor import (
    AppointmentData,
    AppointmentProcessor,
    NotificationType,
)
from sanatorio_allende.services.ntfy import reservar_button, send_ntfy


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
    ) -> None:
        """
        Publish an appointment update to the patient's ntfy.sh topic

        Args:
            appointment_data: Appointment information
            appointment_datetime: The appointment datetime
            notification_type: Type of notification (new, updated, lost)
            ntfy_topic: The patient's ntfy.sh topic; nothing is sent without one
            booking_token: When given, the ntfy message gets a Reservar button
        """
        if not ntfy_topic:
            return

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

        ntfy_result = send_ntfy(
            ntfy_topic,
            title,
            body,
            actions=[reservar_button(booking_token)] if booking_token else None,
        )
        print(
            "ntfy notification sent"
            if ntfy_result.success
            else f"ntfy notification failed: {ntfy_result.error}"
        )
