import datetime
from typing import Any, Dict, Optional

from django.contrib.auth.models import User

from sanatorio_allende.services.appointment_processor import (
    AppointmentData,
    AppointmentProcessor,
    NotificationType,
)
from sanatorio_allende.services.ntfy import reservar_button, send_ntfy
from sanatorio_allende.services.push_notifications import PushNotificationService


class AppointmentNotificationService:
    """Service for handling appointment notifications"""

    @classmethod
    def send_appointment_notification(
        cls,
        appointment_data: AppointmentData,
        appointment_datetime: datetime.datetime,
        notification_type: NotificationType,
        user: User,
        ntfy_topic: str = "",
        booking_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send push notification for appointment updates

        Args:
            appointment_data: Appointment information
            appointment_datetime: The appointment datetime
            message_type: Type of message ("new", "lost", etc.)
            user: The user to send notification to
            ntfy_topic: The patient's ntfy.sh topic to also publish to, if any
            booking_token: When given, the ntfy message gets a Reservar button

        Returns:
            Dictionary with notification result
        """
        # Format datetime for display
        datetime_str = AppointmentProcessor.format_appointment_datetime(
            appointment_datetime
        )

        # Create notification title
        if notification_type == NotificationType.NEW:
            push_title = (
                f"¡Nuevo turno! - {appointment_data.patient_dni} - "
                f"{appointment_data.doctor_name} - {datetime_str}"
            )
        elif notification_type == NotificationType.UPDATED:
            push_title = (
                f"Turno actualizado - {appointment_data.patient_dni} - "
                f"{appointment_data.doctor_name} - {datetime_str}"
            )
        else:
            push_title = (
                f"Turno perdido - {appointment_data.patient_dni} - "
                f"{appointment_data.doctor_name} - {datetime_str}"
            )

        # Create notification data
        notification_data = AppointmentProcessor.create_notification_data(
            appointment_data, appointment_datetime, notification_type
        )

        body = (
            f"{appointment_data.doctor_name} - {appointment_data.especialidad_name} "
            f"({appointment_data.tipo_de_turno_name})"
        )

        # Send push notification
        push_result = PushNotificationService.send_notification(
            title=push_title,
            body=body,
            data={"type": "appointment_update", "appointment": notification_data},
            sound="default",
            priority="high",
            user=user,
        )

        if ntfy_topic:
            ntfy_result = send_ntfy(
                ntfy_topic,
                push_title,
                body,
                actions=[reservar_button(booking_token)] if booking_token else None,
            )
            print(
                "ntfy notification sent"
                if ntfy_result.success
                else f"ntfy notification failed: {ntfy_result.error}"
            )

        return push_result

    @classmethod
    def log_notification_result(
        cls,
        push_result: Dict[str, Any],
        appointment_data: AppointmentData,
        notification_type: NotificationType,
    ) -> None:
        """
        Log notification results (for use in command output)

        Args:
            push_result: Result from push notification service
            appointment_data: Appointment information
            notification_type: Type of notification sent
        """
        if push_result["success"]:
            print(
                f"Push notification sent to {push_result['sent_count']}/"
                f"{push_result['total_devices']} devices for {appointment_data.doctor_name}"
            )

            # Log receipt IDs if available
            if push_result.get("receipt_ids"):
                print(f"Receipt IDs generated: {len(push_result['receipt_ids'])}")

            # Log any errors that occurred
            if push_result.get("errors"):
                print(
                    f"Some push notification errors: {len(push_result['errors'])} errors"
                )
                for error in push_result["errors"]:
                    print(f"  - {error}")
        else:
            print(
                f"Push notification failed: {push_result.get('error', 'Unknown error')} "
                f"for {appointment_data.doctor_name}"
            )
