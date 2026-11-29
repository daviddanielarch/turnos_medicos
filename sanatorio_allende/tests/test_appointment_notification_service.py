import datetime
from typing import Any
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from sanatorio_allende.services.appointment_notification_service import (
    AppointmentNotificationService,
)
from sanatorio_allende.services.appointment_processor import (
    AppointmentData,
    NotificationType,
)

# Sunday 30 November 2025 in Córdoba
NOW = datetime.datetime(
    2025, 11, 30, 9, 0, tzinfo=ZoneInfo("America/Argentina/Cordoba")
)
# Thursday 4 December 2025, 10:30 in Córdoba, as Postgres hands it back
APPOINTMENT = datetime.datetime(2025, 12, 4, 13, 30, tzinfo=datetime.timezone.utc)

DERMATOLOGY = AppointmentData(
    doctor_name="DRA. PEREYRA",
    especialidad_name="DERMATOLOGIA",
    tipo_de_turno_name="PRIMERA VEZ",
    patient_name="María González",
    desired_timeframe="anytime",
)


class TestAppointmentNotificationText:
    """The day and time lead the title, so phones that cut it still show them"""

    @pytest.mark.parametrize(
        "notification_type, title",
        [
            (NotificationType.NEW, "¡Nuevo turno! jueves 4/12, 10:30"),
            (NotificationType.UPDATED, "Turno actualizado jueves 4/12, 10:30"),
            (NotificationType.LOST, "Turno perdido jueves 4/12, 10:30"),
        ],
    )
    @patch("django.utils.timezone.now", return_value=NOW)
    @patch("sanatorio_allende.services.appointment_notification_service.send_web_push")
    def test_title_says_when_and_body_says_with_whom_and_for_whom(
        self,
        mock_push: Any,
        _now: Any,
        notification_type: NotificationType,
        title: str,
    ) -> None:
        user = object()

        AppointmentNotificationService.send_appointment_notification(
            DERMATOLOGY, APPOINTMENT, notification_type, user=user  # type: ignore[arg-type]
        )

        pushed_to, message = mock_push.call_args[0]
        assert pushed_to is user
        assert message.title == title
        assert message.body == (
            "Dra. Pereyra · Dermatologia · Primera Vez · para María González"
        )
