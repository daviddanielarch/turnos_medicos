import datetime
import json
from typing import Any, Dict, Iterator, List
from unittest.mock import patch

import pytest
import sentry_sdk
from conftest import (
    TEST_DURACION_INDIVIDUAL,
    TEST_ESPECIALIDAD_ID,
    TEST_ID_ITEM_PLANTILLA,
    TEST_ID_PLANTILLA_TURNO,
    TEST_FINANCIADOR_ID,
    TEST_PATIENT_ID,
    TEST_PLAN_ID,
    TEST_PRESTACION_ID,
    TEST_RECURSO_ID,
    TEST_SERVICIO_ID,
    TEST_SUCURSAL_ID,
    TEST_TIPO_RECURSO_ID,
)
from django.conf import settings
from django.core.management import call_command
from django.utils import timezone
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from sanatorio_allende.allende_api import AllendeDoctor
from sanatorio_allende.services.appointment_search import ALLENDE_CLIENT_SYSTEM_ID
from sanatorio_allende.models import BestAppointmentFound

RAILWAY_CRON_CONFIG = settings.BASE_DIR / "terraform" / "configs" / "buscar_turnos.json"


class CheckInRecorder(Transport):
    """Stands in for Sentry's ingestion endpoint and keeps the cron check-ins"""

    def __init__(self) -> None:
        super().__init__()
        self.check_ins: List[Dict[str, Any]] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        for item in envelope.items:
            check_in = item.payload.json
            if item.type == "check_in" and check_in is not None:
                self.check_ins.append(check_in)


@pytest.fixture
def sentry_check_ins() -> Iterator[List[Dict[str, Any]]]:
    """The check-ins the code under test sends to Sentry, in order"""
    recorder = CheckInRecorder()
    client = sentry_sdk.Client(
        dsn="https://public@sentry.invalid/1", transport=recorder
    )
    with sentry_sdk.isolation_scope() as scope:
        scope.set_client(client)
        yield recorder.check_ins


class TestFindAppointmentsCommand:
    """Test the payload the command sends to Allende"""

    @pytest.mark.django_db
    @patch("sanatorio_allende.management.commands.find_appointments.Allende")
    @patch("sanatorio_allende.management.commands.find_appointments.AllendeAuthService")
    def test_search_payload_includes_client_system_id(
        self,
        mock_auth_service: Any,
        mock_allende: Any,
        find_appointment: Any,
        patient: Any,
        user: Any,
    ) -> None:
        """
        Allende answers 200 with an empty result set when IdSistemaCliente is
        missing, so an absent field looks exactly like "no appointments" and the
        search goes blind. Pin the field down.
        """
        mock_allende.return_value.search_best_date_appointment.return_value = None

        call_command("find_appointments")

        mock_allende.return_value.search_best_date_appointment.assert_called_once()
        doctor_data = mock_allende.return_value.search_best_date_appointment.call_args[
            0
        ][0]
        assert doctor_data["IdSistemaCliente"] == ALLENDE_CLIENT_SYSTEM_ID

    @pytest.mark.django_db
    @patch("sanatorio_allende.management.commands.find_appointments.Allende")
    @patch("sanatorio_allende.management.commands.find_appointments.AllendeAuthService")
    def test_search_payload_carries_patient_and_appointment_ids(
        self,
        mock_auth_service: Any,
        mock_allende: Any,
        find_appointment: Any,
        patient: Any,
        user: Any,
    ) -> None:
        """Test that the rest of the search criteria reach Allende unchanged"""
        mock_allende.return_value.search_best_date_appointment.return_value = None

        call_command("find_appointments")

        doctor_data = mock_allende.return_value.search_best_date_appointment.call_args[
            0
        ][0]
        assert doctor_data == {
            "IdPaciente": TEST_PATIENT_ID,
            "IdServicio": TEST_SERVICIO_ID,
            "IdSucursal": TEST_SUCURSAL_ID,
            "IdRecurso": TEST_RECURSO_ID,
            "IdEspecialidad": TEST_ESPECIALIDAD_ID,
            "IdTipoRecurso": TEST_TIPO_RECURSO_ID,
            "ControlarEdad": False,
            "IdSistemaCliente": ALLENDE_CLIENT_SYSTEM_ID,
            "IdFinanciador": TEST_FINANCIADOR_ID,
            "IdPlan": TEST_PLAN_ID,
            "Prestaciones": [
                {
                    "IdPrestacion": TEST_PRESTACION_ID,
                    "IdItemSolicitudEstudios": 0,
                }
            ],
        }

    @pytest.mark.django_db
    @patch("sanatorio_allende.management.commands.find_appointments.Allende")
    @patch("sanatorio_allende.management.commands.find_appointments.AllendeAuthService")
    def test_inactive_appointments_are_not_searched(
        self,
        mock_auth_service: Any,
        mock_allende: Any,
        find_appointment: Any,
        patient: Any,
        user: Any,
    ) -> None:
        """Test that deactivated searches are left alone"""
        find_appointment.active = False
        find_appointment.save(update_fields=["active"])

        call_command("find_appointments")

        mock_allende.return_value.search_best_date_appointment.assert_not_called()


class TestSpecialtySearch:
    """A search without a doctor looks for the earliest appointment of any doctor"""

    SPECIALTY_DOCTOR = AllendeDoctor(
        id_recurso=777, id_tipo_recurso=1, name="DRA. TRAUMA"
    )

    @pytest.mark.django_db
    @patch("sanatorio_allende.management.commands.find_appointments.Allende")
    @patch("sanatorio_allende.management.commands.find_appointments.AllendeAuthService")
    def test_books_against_the_doctor_with_the_earliest_appointment(
        self,
        mock_auth_service: Any,
        mock_allende: Any,
        specialty_find_appointment: Any,
        patient: Any,
    ) -> None:
        allende = mock_allende.return_value
        allende.find_doctor_with_earliest_appointment.return_value = (
            self.SPECIALTY_DOCTOR
        )
        slot_datetime = timezone.now() + datetime.timedelta(days=3)
        allende.search_best_date_appointment.return_value = {
            "datetime": slot_datetime,
            "duracion_individual": TEST_DURACION_INDIVIDUAL,
            "id_plantilla_turno": TEST_ID_PLANTILLA_TURNO,
            "id_item_plantilla": TEST_ID_ITEM_PLANTILLA,
        }

        call_command("find_appointments")

        specialty_criteria = allende.find_doctor_with_earliest_appointment.call_args[0][
            0
        ]
        assert specialty_criteria["IdRecurso"] == 0
        assert specialty_criteria["IdTipoRecurso"] == 0
        assert specialty_criteria["IdEspecialidad"] == TEST_ESPECIALIDAD_ID
        assert specialty_criteria["IdServicio"] == TEST_SERVICIO_ID
        assert specialty_criteria["IdSucursal"] == TEST_SUCURSAL_ID
        assert specialty_criteria["IdSistemaCliente"] == ALLENDE_CLIENT_SYSTEM_ID

        doctor_criteria = allende.search_best_date_appointment.call_args[0][0]
        assert doctor_criteria == {
            **specialty_criteria,
            "IdRecurso": 777,
            "IdTipoRecurso": 1,
        }

        found = BestAppointmentFound.objects.get(
            appointment_wanted=specialty_find_appointment
        )
        assert found.datetime == slot_datetime
        assert found.id_recurso == 777
        assert found.id_tipo_recurso == 1
        assert found.doctor_name == "DRA. TRAUMA"
        assert found.id_plantilla_turno == TEST_ID_PLANTILLA_TURNO

    @pytest.mark.django_db
    @patch("sanatorio_allende.management.commands.find_appointments.Allende")
    @patch("sanatorio_allende.management.commands.find_appointments.AllendeAuthService")
    def test_nothing_found_when_no_doctor_of_the_specialty_has_appointments(
        self,
        mock_auth_service: Any,
        mock_allende: Any,
        specialty_find_appointment: Any,
        patient: Any,
    ) -> None:
        allende = mock_allende.return_value
        allende.find_doctor_with_earliest_appointment.return_value = None

        call_command("find_appointments")

        allende.search_best_date_appointment.assert_not_called()
        assert not BestAppointmentFound.objects.filter(
            appointment_wanted=specialty_find_appointment
        ).exists()

    @pytest.mark.django_db
    @patch("sanatorio_allende.management.commands.find_appointments.Allende")
    @patch("sanatorio_allende.management.commands.find_appointments.AllendeAuthService")
    def test_doctor_search_keeps_the_chosen_doctor_on_the_appointment(
        self,
        mock_auth_service: Any,
        mock_allende: Any,
        find_appointment: Any,
        patient: Any,
    ) -> None:
        allende = mock_allende.return_value
        allende.search_best_date_appointment.return_value = {
            "datetime": timezone.now() + datetime.timedelta(days=3),
        }

        call_command("find_appointments")

        allende.find_doctor_with_earliest_appointment.assert_not_called()
        found = BestAppointmentFound.objects.get(appointment_wanted=find_appointment)
        assert found.id_recurso == TEST_RECURSO_ID
        assert found.id_tipo_recurso == TEST_TIPO_RECURSO_ID
        assert found.doctor_name == find_appointment.doctor_name


class TestFindAppointmentsMonitor:
    """
    Sentry alerts when the scheduled search stops checking in, which is the only
    signal that the job is no longer running at all.
    """

    @pytest.mark.django_db
    def test_run_checks_in_when_it_starts_and_when_it_finishes(
        self, sentry_check_ins: List[Dict[str, Any]]
    ) -> None:
        call_command("find_appointments")

        assert [check_in["status"] for check_in in sentry_check_ins] == [
            "in_progress",
            "ok",
        ]
        started, finished = sentry_check_ins
        assert started["monitor_slug"] == "buscar-turnos"
        assert finished["monitor_slug"] == "buscar-turnos"
        assert finished["check_in_id"] == started["check_in_id"]

    @pytest.mark.django_db
    @patch("sanatorio_allende.management.commands.find_appointments.Allende")
    @patch("sanatorio_allende.management.commands.find_appointments.AllendeAuthService")
    def test_run_that_crashes_checks_in_as_failed(
        self,
        mock_auth_service: Any,
        mock_allende: Any,
        sentry_check_ins: List[Dict[str, Any]],
        find_appointment: Any,
        patient: Any,
        user: Any,
    ) -> None:
        mock_allende.return_value.search_best_date_appointment.side_effect = (
            RuntimeError("Allende is down")
        )

        with pytest.raises(RuntimeError, match="Allende is down"):
            call_command("find_appointments")

        assert [check_in["status"] for check_in in sentry_check_ins] == [
            "in_progress",
            "error",
        ]

    @pytest.mark.django_db
    def test_monitor_expects_the_schedule_railway_runs_the_job_on(
        self, sentry_check_ins: List[Dict[str, Any]]
    ) -> None:
        """
        Sentry decides a run was missed from the schedule the job reports, so a
        schedule that drifts from the real one means false or missing alerts.
        """
        railway_schedule = json.loads(RAILWAY_CRON_CONFIG.read_text())["deploy"][
            "cronSchedule"
        ]

        call_command("find_appointments")

        assert sentry_check_ins[0]["monitor_config"]["schedule"] == {
            "type": "crontab",
            "value": railway_schedule,
        }
