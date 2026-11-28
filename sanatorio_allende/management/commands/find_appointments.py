import time
from typing import TYPE_CHECKING, Any

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import connection
from sentry_sdk.crons import monitor

from sanatorio_allende.allende_api import Allende
from sanatorio_allende.models import FindAppointment, PacienteAllende
from sanatorio_allende.services.appointment_handler import (
    AppointmentActionType,
    AppointmentHandler,
)
from sanatorio_allende.services.appointment_search import find_best_appointment
from sanatorio_allende.services.auth import AllendeAuthService

if TYPE_CHECKING:
    from sentry_sdk._types import MonitorConfig

# Sentry alerts when the job stops checking in. Nothing else notices a job that
# simply is not running any more, and without it no appointment is searched and
# no Allende token is renewed.
SENTRY_MONITOR_SLUG = "buscar-turnos"
SENTRY_MONITOR_CONFIG: "MonitorConfig" = {
    # Must be the schedule Railway runs this command on
    # (terraform/configs/buscar_turnos.json), or Sentry expects runs that never come.
    "schedule": {"type": "crontab", "value": "*/5 * * * *"},
    "timezone": "UTC",
    # Minutes a run may start late before it counts as missed
    "checkin_margin": 5,
    # Minutes a run may take before it counts as hung
    "max_runtime": 10,
    # Railway skips a run while the previous one is still going, so one missed or
    # failed run is not worth an alert; three in a row are.
    "failure_issue_threshold": 3,
    "recovery_threshold": 1,
}


class Command(BaseCommand):
    help = "Find medical appointments"

    def check_database_connectivity(
        self, max_retries: int = 10, retry_delay: int = 2
    ) -> bool:
        """
        Check if the database is accessible, since the database needs to wake up.
        """
        self.stdout.write("Checking database connectivity...")

        for attempt in range(max_retries):
            try:
                with connection.cursor() as cursor:
                    # Simple query to wake up the database
                    cursor.execute("SELECT 1")
                    cursor.fetchone()

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Database connection successful (attempt {attempt + 1})"
                    )
                )
                return True

            except Exception as e:
                self.stdout.write(
                    self.style.WARNING(
                        f"Database connection attempt {attempt + 1} failed: {str(e)}"
                    )
                )

                if attempt < max_retries - 1:
                    self.stdout.write(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    # Increase delay for subsequent attempts
                    retry_delay *= 2
                else:
                    self.stdout.write(
                        self.style.ERROR(
                            "Failed to connect to database after all retries"
                        )
                    )
                    return False

        return False

    @monitor(monitor_slug=SENTRY_MONITOR_SLUG, monitor_config=SENTRY_MONITOR_CONFIG)
    def handle(self, *args: Any, **options: Any) -> None:
        if not self.check_database_connectivity():
            self.stdout.write(
                self.style.ERROR("Cannot proceed without database connectivity")
            )
            return

        self.stdout.write("Starting appointment search...")

        for patient in PacienteAllende.objects.all():
            # A login failure for one patient must not stop the search for the rest
            try:
                AllendeAuthService(patient).login()
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"Skipping patient {patient.id}: {str(e)}")
                )
                continue

            assert isinstance(patient.id_paciente, str)
            assert isinstance(patient.user, User)

            allende = Allende(patient.token)
            appointments_to_find = FindAppointment.objects.filter(
                active=True, patient=patient
            )

            self.stdout.write(
                f"Found {appointments_to_find.count()} active appointments to check"
            )

            for appointment_to_find in appointments_to_find:
                self.stdout.write(f"Checking appointments for {appointment_to_find}")

                new_best_appointment_data = find_best_appointment(
                    allende, appointment_to_find, patient
                )
                result = AppointmentHandler.process_appointment(
                    appointment_to_find=appointment_to_find,
                    patient=patient,
                    user=patient.user,
                    new_appointment_data=new_best_appointment_data,
                )

                # Log result
                if (
                    result.action == AppointmentActionType.CREATED
                    or result.action == AppointmentActionType.UPDATED
                ):
                    self.stdout.write(self.style.SUCCESS(result.message))
                elif result.action == AppointmentActionType.REMOVED:
                    self.stdout.write(self.style.WARNING(result.message))
                elif result.action == AppointmentActionType.SKIPPED:
                    self.stdout.write(self.style.WARNING(result.message))
                else:
                    self.stdout.write(result.message)

        self.stdout.write(
            self.style.SUCCESS("Appointment search completed successfully")
        )
