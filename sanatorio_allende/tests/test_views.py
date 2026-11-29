import json
from datetime import timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import requests
from conftest import (
    TEST_DOCTOR_FIELDS,
    TEST_CONFIRMED_ID_TURNO,
    TEST_DURACION_INDIVIDUAL,
    TEST_ESPECIALIDAD_ID,
    TEST_FINANCIADOR_ID,
    TEST_ITEM_PLANTILLA_ID,
    TEST_PATIENT_ID,
    TEST_PATIENT_PASSWORD,
    TEST_PLAN_ID,
    TEST_PLANTILLA_TURNO_ID,
    TEST_PRESTACION_ID,
    TEST_RECURSO_ID,
    TEST_SERVICIO_ID,
    TEST_SUCURSAL_ID,
    TEST_TIPO_PRESTACION_ID,
    TEST_TIPO_RECURSO_ID,
    TEST_TIPO_TURNO_ID,
    FakeAllende,
)
from django.conf import settings
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from sanatorio_allende.auth0_middleware import is_public_path
from sanatorio_allende.models import (
    BestAppointmentFound,
    FindAppointment,
    PacienteAllende,
    PushSubscription,
)


class TestDoctorListView:
    """Test cases for DoctorListView"""

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_get_doctors_success(
        self, mock_post: Any, client: Any, patient: PacienteAllende
    ) -> None:
        """Test successful GET request to list doctors"""
        # Mock the Allende API response
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {
                    "Especialidades": [],
                    "Profesionales": [
                        {
                            "IdRecurso": TEST_RECURSO_ID,
                            "IdTipoRecurso": TEST_TIPO_RECURSO_ID,
                            "NumeroMatricula": 12345,
                            "Nombre": "Dr. Juan Pérez",
                            "IdEspecialidad": TEST_ESPECIALIDAD_ID,
                            "Especialidad": "Cardiología",
                            "IdServicio": TEST_SERVICIO_ID,
                            "Servicio": "Cardiología",
                            "IdSucursal": TEST_SUCURSAL_ID,
                            "Sucursal": "Centro",
                        }
                    ],
                },
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_doctors")
        response = client.get(url, {"patient_id": patient.id})

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert "doctors" in data
        assert len(data["doctors"]["Profesionales"]) == 1
        assert data["doctors"]["Profesionales"][0]["Nombre"] == "Dr. Juan Pérez"
        assert data["doctors"]["Profesionales"][0]["Especialidad"] == "Cardiología"
        assert data["doctors"]["Profesionales"][0]["Sucursal"] == "Centro"

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_get_doctors_with_pattern(
        self, mock_post: Any, client: Any, patient: PacienteAllende
    ) -> None:
        """Test GET request with pattern parameter"""
        # Mock the Allende API response
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {"Especialidades": [], "Profesionales": []},
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_doctors")
        response = client.get(url, {"pattern": "cardio", "patient_id": patient.id})

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert "doctors" in data

        # Verify the pattern was passed to the API
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert "Criterio" in call_args[1]["json"]
        assert call_args[1]["json"]["Criterio"] == "cardio"

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_get_doctors_empty(
        self, mock_post: Any, client: Any, patient: PacienteAllende
    ) -> None:
        """Test GET request when no doctors exist"""
        # Mock the Allende API response
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {"Especialidades": [], "Profesionales": []},
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_doctors")
        response = client.get(url, {"patient_id": patient.id})

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert "doctors" in data
        assert len(data["doctors"]["Profesionales"]) == 0


class TestAppointmentTypeListView:
    """Test cases for AppointmentTypeListView"""

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.get")
    def test_get_appointment_types_success(
        self, mock_get: Any, client: Any, patient: PacienteAllende
    ) -> None:
        """Test successful GET request to list appointment types"""
        # Mock the Allende API response
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: [
                    {
                        "IdTipoPrestacion": TEST_TIPO_TURNO_ID,
                        "Activo": True,
                        "HabilitadaTelemedicina": False,
                        "Prefacturables": "420101-CONSULTA MEDICA\n",
                        "Id": TEST_TIPO_PRESTACION_ID,
                        "Nombre": "CONSULTA",
                    }
                ],
            },
        )()
        mock_get.return_value = mock_response

        url = reverse("sanatorio_allende:api_appointment_types")
        response = client.get(
            url,
            {
                "patient_id": patient.id,
                "id_especialidad": str(TEST_ESPECIALIDAD_ID),
                "id_servicio": str(TEST_SERVICIO_ID),
                "id_sucursal": str(TEST_SUCURSAL_ID),
            },
        )

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert len(data["appointment_types"]) == 1
        assert data["appointment_types"][0]["Nombre"] == "CONSULTA"
        assert data["appointment_types"][0]["IdTipoPrestacion"] == TEST_TIPO_TURNO_ID
        assert data["appointment_types"][0]["Id"] == TEST_TIPO_PRESTACION_ID

    @pytest.mark.django_db
    def test_get_appointment_types_missing_parameters(
        self, client: Any, patient: PacienteAllende
    ) -> None:
        """Test GET request without required parameters"""
        url = reverse("sanatorio_allende:api_appointment_types")
        response = client.get(url, {"patient_id": patient.id})

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert (
            "id_especialidad, id_servicio, and id_sucursal are required"
            in data["error"]
        )

    @pytest.mark.django_db
    def test_get_appointment_types_missing_id_especialidad(
        self, client: Any, patient: PacienteAllende
    ) -> None:
        """Test GET request without id_especialidad parameter"""
        url = reverse("sanatorio_allende:api_appointment_types")
        response = client.get(
            url,
            {
                "patient_id": patient.id,
                "id_servicio": str(TEST_SERVICIO_ID),
                "id_sucursal": str(TEST_SUCURSAL_ID),
            },
        )

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert (
            "id_especialidad, id_servicio, and id_sucursal are required"
            in data["error"]
        )

    @pytest.mark.django_db
    def test_get_appointment_types_missing_id_servicio(
        self, client: Any, patient: PacienteAllende
    ) -> None:
        """Test GET request without id_servicio parameter"""
        url = reverse("sanatorio_allende:api_appointment_types")
        response = client.get(
            url,
            {
                "patient_id": patient.id,
                "id_especialidad": str(TEST_ESPECIALIDAD_ID),
                "id_sucursal": str(TEST_SUCURSAL_ID),
            },
        )

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert (
            "id_especialidad, id_servicio, and id_sucursal are required"
            in data["error"]
        )

    @pytest.mark.django_db
    def test_get_appointment_types_missing_id_sucursal(
        self, client: Any, patient: PacienteAllende
    ) -> None:
        """Test GET request without id_sucursal parameter"""
        url = reverse("sanatorio_allende:api_appointment_types")
        response = client.get(
            url,
            {
                "patient_id": patient.id,
                "id_especialidad": str(TEST_ESPECIALIDAD_ID),
                "id_servicio": str(TEST_SERVICIO_ID),
            },
        )

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert (
            "id_especialidad, id_servicio, and id_sucursal are required"
            in data["error"]
        )


class TestFindAppointmentView:
    """Test cases for FindAppointmentView"""

    @pytest.mark.django_db
    def test_get_find_appointments_for_other_user(
        self, evil_client: Any, find_appointment: Any
    ) -> None:
        """Test successful GET request to list find appointments"""
        url = reverse("sanatorio_allende:api_find_appointments")
        response = evil_client.get(url, {"patient_id": find_appointment.patient.id})

        assert response.status_code == 401

    @pytest.mark.django_db
    def test_get_find_appointments_success(
        self, client: Any, find_appointment: Any
    ) -> None:
        """Test successful GET request to list find appointments"""
        url = reverse("sanatorio_allende:api_find_appointments")
        response = client.get(url, {"patient_id": find_appointment.patient.id})

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert len(data["appointments"]) == 1
        assert data["appointments"][0]["name"] == find_appointment.doctor_name
        assert data["appointments"][0]["enabled"] == find_appointment.active
        assert data["appointments"][0]["especialidad"] == find_appointment.especialidad
        assert data["appointments"][0]["location"] == find_appointment.sucursal
        assert (
            data["appointments"][0]["tipo_de_turno"]
            == find_appointment.nombre_tipo_prestacion
        )

        assert data["appointments"][0]["doctor_id"] == find_appointment.id_recurso
        assert (
            data["appointments"][0]["tipo_de_turno_id"]
            == find_appointment.id_tipo_prestacion
        )
        assert (
            data["appointments"][0]["desired_timeframe"]
            == find_appointment.desired_timeframe
        )

    @pytest.mark.django_db
    def test_post_create_appointment_for_other_user(
        self, evil_client: Any, patient: Any
    ) -> None:
        """Test POST request for other user"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "id_servicio": TEST_SERVICIO_ID,
            "id_sucursal": TEST_SUCURSAL_ID,
            "id_recurso": TEST_RECURSO_ID,
            "id_especialidad": TEST_ESPECIALIDAD_ID,
            "id_tipo_recurso": TEST_TIPO_RECURSO_ID,
            "id_prestacion": TEST_PRESTACION_ID,
            "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
            "nombre_tipo_prestacion": "CONSULTA",
            "patient_id": patient.id,
            "doctor_name": "Dr. Juan Pérez",
            "servicio": "Cardiología",
            "sucursal": "Centro",
            "especialidad": "Cardiología",
        }
        response = evil_client.post(
            url, json.dumps(data), content_type="application/json"
        )

        assert response.status_code == 401

    @pytest.mark.django_db
    def test_post_create_appointment_success(self, client: Any, patient: Any) -> None:
        """Test successful POST request to create appointment"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "id_servicio": TEST_SERVICIO_ID,
            "id_sucursal": TEST_SUCURSAL_ID,
            "id_recurso": TEST_RECURSO_ID,
            "id_especialidad": TEST_ESPECIALIDAD_ID,
            "id_tipo_recurso": TEST_TIPO_RECURSO_ID,
            "id_prestacion": TEST_PRESTACION_ID,
            "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
            "nombre_tipo_prestacion": "CONSULTA",
            "patient_id": patient.id,
            "doctor_name": "Dr. Juan Pérez",
            "servicio": "Cardiología",
            "sucursal": "Centro",
            "especialidad": "Cardiología",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert "Appointment created successfully" in data["message"]
        assert "appointment_id" in data

        created_appointment = FindAppointment.objects.get(id=data["appointment_id"])
        assert created_appointment.doctor_name == "Dr. Juan Pérez"
        assert created_appointment.id_servicio == TEST_SERVICIO_ID
        assert created_appointment.id_sucursal == TEST_SUCURSAL_ID
        assert created_appointment.id_recurso == TEST_RECURSO_ID
        assert created_appointment.id_especialidad == TEST_ESPECIALIDAD_ID
        assert created_appointment.id_tipo_recurso == TEST_TIPO_RECURSO_ID
        assert created_appointment.id_prestacion == TEST_PRESTACION_ID
        assert created_appointment.id_tipo_prestacion == TEST_TIPO_PRESTACION_ID
        assert created_appointment.nombre_tipo_prestacion == "CONSULTA"
        assert created_appointment.patient == patient
        assert created_appointment.active is True
        assert created_appointment.desired_timeframe == "anytime"

    @pytest.mark.django_db
    def test_post_create_appointment_missing_parameters(self, client: Any) -> None:
        """Test POST request with missing parameters"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "id_servicio": TEST_SERVICIO_ID,
            "id_sucursal": TEST_SUCURSAL_ID,
            "id_recurso": TEST_RECURSO_ID,
            "id_especialidad": TEST_ESPECIALIDAD_ID,
            "id_tipo_recurso": TEST_TIPO_RECURSO_ID,
            # Missing id_prestacion, id_tipo_prestacion and nombre_tipo_prestacion
            "patient_id": 1,
            "doctor_name": "Dr. Juan Pérez",
            "servicio": "Cardiología",
            "sucursal": "Centro",
            "especialidad": "Cardiología",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert (
            "id_servicio, id_sucursal, id_especialidad, id_prestacion, id_tipo_prestacion, and nombre_tipo_prestacion are required"
            in response_data["error"]
        )

    @pytest.mark.django_db
    def test_post_create_appointment_patient_not_found(self, client: Any) -> None:
        """Test POST request with non-existent patient"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "id_servicio": TEST_SERVICIO_ID,
            "id_sucursal": TEST_SUCURSAL_ID,
            "id_recurso": TEST_RECURSO_ID,
            "id_especialidad": TEST_ESPECIALIDAD_ID,
            "id_tipo_recurso": TEST_TIPO_RECURSO_ID,
            "id_prestacion": TEST_PRESTACION_ID,
            "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
            "nombre_tipo_prestacion": "CONSULTA",
            "patient_id": 999,
            "doctor_name": "Dr. Juan Pérez",
            "servicio": "Cardiología",
            "sucursal": "Centro",
            "especialidad": "Cardiología",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 404

    @pytest.mark.django_db
    def test_post_create_appointment_existing_appointment(
        self, client: Any, find_appointment: Any
    ) -> None:
        """Test POST request when appointment already exists"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "id_servicio": find_appointment.id_servicio,
            "id_sucursal": find_appointment.id_sucursal,
            "id_recurso": find_appointment.id_recurso,
            "id_especialidad": find_appointment.id_especialidad,
            "id_tipo_recurso": find_appointment.id_tipo_recurso,
            "id_prestacion": find_appointment.id_prestacion,
            "id_tipo_prestacion": find_appointment.id_tipo_prestacion,
            "nombre_tipo_prestacion": find_appointment.nombre_tipo_prestacion,
            "patient_id": find_appointment.patient.id,
            "doctor_name": find_appointment.doctor_name,
            "servicio": find_appointment.servicio,
            "sucursal": find_appointment.sucursal,
            "especialidad": find_appointment.especialidad,
            "desired_timeframe": "2 weeks",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert "Appointment updated successfully" in data["message"]

        # Verify the appointment was updated
        find_appointment.refresh_from_db()
        assert find_appointment.desired_timeframe == "2 weeks"

    @pytest.mark.django_db
    def test_post_create_appointment_invalid_timeframe(
        self, client: Any, patient: Any
    ) -> None:
        """Test POST request with invalid desired_timeframe value"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "id_servicio": TEST_SERVICIO_ID,
            "id_sucursal": TEST_SUCURSAL_ID,
            "id_recurso": TEST_RECURSO_ID,
            "id_especialidad": TEST_ESPECIALIDAD_ID,
            "id_tipo_recurso": TEST_TIPO_RECURSO_ID,
            "id_prestacion": TEST_PRESTACION_ID,
            "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
            "nombre_tipo_prestacion": "CONSULTA",
            "patient_id": patient.id,
            "doctor_name": "Dr. Juan Pérez",
            "servicio": "Cardiología",
            "sucursal": "Centro",
            "especialidad": "Cardiología",
            "desired_timeframe": "invalid_timeframe",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        assert "desired_timeframe must be one of" in response.json()["error"]
        assert not FindAppointment.objects.exists()

    @pytest.mark.django_db
    def test_patch_update_appointment_for_other_user(
        self, evil_client: Any, find_appointment: Any
    ) -> None:
        """Test PATCH request for other user"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "appointment_id": find_appointment.id,
            "active": False,
        }
        response = evil_client.patch(
            url, json.dumps(data), content_type="application/json"
        )

        assert response.status_code == 401

    @pytest.mark.django_db
    def test_patch_update_appointment_status_success(
        self, client: Any, find_appointment: Any
    ) -> None:
        """Test successful PATCH request to update appointment status"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "appointment_id": find_appointment.id,
            "active": False,
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert "inactive" in data["message"]

        # Verify the appointment was actually updated
        find_appointment.refresh_from_db()
        assert find_appointment.active is False

    @pytest.mark.django_db
    def test_patch_update_appointment_missing_parameters(self, client: Any) -> None:
        """Test PATCH request with missing parameters"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {"appointment_id": 1}  # Nothing to change
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert (
            "appointment_id and at least one of active, desired_timeframe or the appointment type are required"
            in response_data["error"]
        )

    @pytest.mark.django_db
    def test_patch_update_appointment_not_found(self, client: Any) -> None:
        """Test PATCH request with non-existent appointment"""
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            "appointment_id": 999,
            "active": False,
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 404


def delete_search(client: Any, body: Any) -> Any:
    url = reverse("sanatorio_allende:api_find_appointments")
    return client.delete(url, json.dumps(body), content_type="application/json")


class TestDeleteFindAppointment:
    """Deleting a search from the app"""

    @pytest.mark.django_db
    def test_deletes_the_search_and_the_appointments_it_found(
        self, client: Any, find_appointment: Any, best_appointment_found: Any
    ) -> None:
        response = delete_search(client, {"appointment_id": find_appointment.id})

        assert response.status_code == 200
        assert json.loads(response.content)["success"] is True
        assert not FindAppointment.objects.filter(id=find_appointment.id).exists()
        assert not BestAppointmentFound.objects.filter(
            id=best_appointment_found.id
        ).exists()

    @pytest.mark.django_db
    def test_keeps_a_search_with_an_upcoming_booked_appointment(
        self, client: Any, find_appointment: Any, best_appointment_found: Any
    ) -> None:
        # The booked appointment is real at Allende and is shown and cancelled
        # through its search, so the search has to stay until it is cancelled
        best_appointment_found.confirmed = True
        best_appointment_found.save()

        response = delete_search(client, {"appointment_id": find_appointment.id})

        assert response.status_code == 409
        assert json.loads(response.content)["error"] == "Has a booked appointment"
        assert FindAppointment.objects.filter(id=find_appointment.id).exists()

    @pytest.mark.django_db
    def test_a_past_booked_appointment_does_not_keep_the_search(
        self, client: Any, find_appointment: Any, best_appointment_found: Any
    ) -> None:
        best_appointment_found.confirmed = True
        best_appointment_found.datetime = timezone.now() - timedelta(days=1)
        best_appointment_found.save()

        response = delete_search(client, {"appointment_id": find_appointment.id})

        assert response.status_code == 200
        assert not FindAppointment.objects.filter(id=find_appointment.id).exists()

    @pytest.mark.django_db
    def test_cannot_delete_another_users_search(
        self, evil_client: Any, find_appointment: Any
    ) -> None:
        response = delete_search(evil_client, {"appointment_id": find_appointment.id})

        assert response.status_code == 404
        assert FindAppointment.objects.filter(id=find_appointment.id).exists()

    @pytest.mark.django_db
    def test_rejects_a_body_without_appointment_id(self, client: Any) -> None:
        response = delete_search(client, {})

        assert response.status_code == 400
        assert json.loads(response.content)["success"] is False


class TestBestAppointmentListView:
    """Test cases for BestAppointmentListView"""

    @pytest.mark.django_db
    def test_get_best_appointments_success(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test successful GET request to list best appointments"""
        url = reverse("sanatorio_allende:api_best_appointments")
        response = client.get(url, {"patient_id": best_appointment_found.patient.id})

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert len(data["best_appointments"]) == 1
        appointment = best_appointment_found.appointment_wanted
        assert data["best_appointments"][0]["doctor_name"] == appointment.doctor_name
        assert data["best_appointments"][0]["especialidad"] == appointment.especialidad
        assert data["best_appointments"][0]["location"] == appointment.sucursal
        assert (
            data["best_appointments"][0]["tipo_de_turno"]
            == appointment.nombre_tipo_prestacion
        )
        assert "best_datetime" in data["best_appointments"][0]

    @pytest.mark.django_db
    def test_get_best_appointments_appointment_for_other_user(
        self, evil_client: Any, best_appointment_found: Any
    ) -> None:
        """Test successful GET request to list best appointments"""
        url = reverse("sanatorio_allende:api_best_appointments")
        response = evil_client.get(
            url, {"patient_id": best_appointment_found.patient.id}
        )

        assert response.status_code == 401

    @pytest.mark.django_db
    def test_get_best_appointments_empty(self, client: Any, patient: Any) -> None:
        """Test GET request when no best appointments exist"""
        url = reverse("sanatorio_allende:api_best_appointments")
        response = client.get(url, {"patient_id": patient.id})

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert len(data["best_appointments"]) == 0

    @pytest.mark.django_db
    def test_get_best_appointments_excludes_not_interested(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test GET request excludes appointments marked as not interested"""
        # Mark the appointment as not interested
        best_appointment_found.not_interested = True
        best_appointment_found.save()

        url = reverse("sanatorio_allende:api_best_appointments")
        response = client.get(url, {"patient_id": best_appointment_found.patient.id})

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data["success"] is True
        assert len(data["best_appointments"]) == 0  # Should be excluded

    @pytest.mark.django_db
    def test_get_best_appointments_includes_interested_and_excludes_not_interested(
        self, client: Any, find_appointment: Any, patient: Any
    ) -> None:
        """Test GET request includes interested appointments and excludes not interested ones"""
        # Create two appointments - one interested, one not interested
        interested_appointment = BestAppointmentFound.objects.create(
            appointment_wanted=find_appointment,
            **TEST_DOCTOR_FIELDS,
            patient=patient,
            datetime=timezone.now() + timedelta(days=1),
            not_interested=False,
        )

        not_interested_appointment = BestAppointmentFound.objects.create(
            appointment_wanted=find_appointment,
            **TEST_DOCTOR_FIELDS,
            patient=patient,
            datetime=timezone.now() + timedelta(days=2),
            not_interested=True,
        )

        url = reverse("sanatorio_allende:api_best_appointments")
        response = client.get(url, {"patient_id": patient.id})

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert len(response_data["best_appointments"]) == 1  # Only the interested one

        # Verify it's the interested appointment
        returned_appointment = response_data["best_appointments"][0]
        assert returned_appointment["id"] == interested_appointment.id

    @pytest.mark.django_db
    def test_get_filters_appointments_in_the_past(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test GET request filters appointments in the past"""
        # Set the datetime to the past
        best_appointment_found.datetime = timezone.now() - timedelta(days=1)
        best_appointment_found.save()

        url = reverse("sanatorio_allende:api_best_appointments")
        response = client.get(url, {"patient_id": best_appointment_found.patient.id})

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert len(response_data["best_appointments"]) == 0

    @pytest.mark.django_db
    def test_patch_mark_appointment_not_interested_success(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test successful PATCH request to mark appointment as not interested"""
        url = reverse("sanatorio_allende:api_best_appointments")
        data = {
            "appointment_id": best_appointment_found.id,
            "not_interested": True,
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert "Appointment marked as not interested" in response_data["message"]

        # Verify the appointment was actually updated
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.not_interested is True

    @pytest.mark.django_db
    def test_patch_mark_appointment_interested_success(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test successful PATCH request to mark appointment as interested"""
        # First mark as not interested
        best_appointment_found.not_interested = True
        best_appointment_found.save()

        url = reverse("sanatorio_allende:api_best_appointments")
        data = {
            "appointment_id": best_appointment_found.id,
            "not_interested": False,
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert "Appointment marked as interested" in response_data["message"]

        # Verify the appointment was actually updated
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.not_interested is False

    @pytest.mark.django_db
    def test_patch_mark_appointment_not_interested_default_value(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test PATCH request with default not_interested value (True)"""
        url = reverse("sanatorio_allende:api_best_appointments")
        data = {
            "appointment_id": best_appointment_found.id,
            # not_interested not provided, should default to True
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert "Appointment marked as not interested" in response_data["message"]

        # Verify the appointment was actually updated
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.not_interested is True

    @pytest.mark.django_db
    def test_patch_mark_appointment_missing_appointment_id(self, client: Any) -> None:
        """Test PATCH request without appointment_id parameter"""
        url = reverse("sanatorio_allende:api_best_appointments")
        data = {
            "not_interested": True,
            # appointment_id missing
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert "appointment_id is required" in str(data["error"])

    @pytest.mark.django_db
    def test_patch_mark_appointment_not_found(self, client: Any) -> None:
        """Test PATCH request with non-existent appointment_id"""
        url = reverse("sanatorio_allende:api_best_appointments")
        data = {
            "appointment_id": 999,
            "not_interested": True,
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 404
        data = json.loads(response.content)
        assert data["success"] is False
        assert "Appointment not found" in str(data["error"])

    @pytest.mark.django_db
    def test_patch_mark_appointment_for_other_user(
        self, evil_client: Any, best_appointment_found: Any
    ) -> None:
        """Test PATCH request for appointment belonging to another user"""
        url = reverse("sanatorio_allende:api_best_appointments")
        data = {
            "appointment_id": best_appointment_found.id,
            "not_interested": True,
        }
        response = evil_client.patch(
            url, json.dumps(data), content_type="application/json"
        )

        assert response.status_code == 401
        data = json.loads(response.content)
        assert data["success"] is False
        assert "Appointment does not belong to the current user" in data["error"]

        # Verify the appointment was not changed
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.not_interested is False

    @pytest.mark.django_db
    def test_patch_mark_appointment_with_patient_no_user(
        self, client: Any, find_appointment: Any, patient: Any
    ) -> None:
        """Test PATCH request for appointment with patient that has no user"""
        # Create a patient without a user
        patient.user = None
        patient.save()

        best_appointment = BestAppointmentFound.objects.create(
            appointment_wanted=find_appointment,
            **TEST_DOCTOR_FIELDS,
            patient=patient,
            datetime=timezone.now(),
        )

        url = reverse("sanatorio_allende:api_best_appointments")
        data = {
            "appointment_id": best_appointment.id,
            "not_interested": True,
        }
        response = client.patch(url, json.dumps(data), content_type="application/json")

        # Should return 401 since patient has no user
        assert response.status_code == 401
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert (
            "Appointment does not belong to the current user" in response_data["error"]
        )


class TestPatientListView:
    """Test cases for PatientListView"""

    @pytest.mark.django_db
    def test_get_patients_success(self, client: Any, patient: Any) -> None:
        """Test successful GET request to list patients"""
        url = reverse("sanatorio_allende:api_patients")
        response = client.get(url)

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert len(response_data["patients"]) == 1
        assert response_data["patients"][0]["name"] == patient.name
        assert response_data["patients"][0]["id_paciente"] == patient.id_paciente
        assert response_data["patients"][0]["docid"] == patient.docid
        assert "updated_at" in response_data["patients"][0]

    @pytest.mark.django_db
    def test_get_patients_empty(self, client: Any) -> None:
        """Test GET request when no patients exist"""
        url = reverse("sanatorio_allende:api_patients")
        response = client.get(url)

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert len(response_data["patients"]) == 0

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_post_create_patient_success(self, mock_post: Any, client: Any) -> None:
        """Test successful POST request to create patient"""
        # Mock the requests.post call in Allende.validate_credentials
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {"Access_token": "token", "Error": ""},
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_patients")
        data = {
            "name": "María García",
            "id_paciente": "67890",
            "docid": "87654321",
            "password": "testpass456",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert "Patient created successfully" in response_data["message"]
        assert "patient_id" in response_data

        created_patient = PacienteAllende.objects.get(id=response_data["patient_id"])
        assert created_patient.name == "María García"
        assert created_patient.id_paciente is None
        assert created_patient.docid == "87654321"
        assert created_patient.password == "testpass456"

        # Verify the mock was called with the expected parameters
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert call_args[0][0] == "https://miportal.sanatorioallende.com/backend/Token"
        assert (
            call_args[1]["json"]["NumeroDocumento"] == "ODc2NTQzMjE="
        )  # base64 encoded docid
        assert (
            call_args[1]["json"]["Password"] == "dGVzdHBhc3M0NTY="
        )  # base64 encoded password

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_post_create_patient_invalid_credentials(
        self, mock_post: Any, client: Any
    ) -> None:
        """Test successful POST request to create patient"""
        # Mock the requests.post call in Allende.validate_credentials
        mock_response = type("MockResponse", (), {"status_code": 400})()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_patients")
        data = {
            "name": "María García",
            "id_paciente": "67890",
            "docid": "87654321",
            "password": "testpass456",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400

    @pytest.mark.django_db
    def test_post_create_patient_missing_parameters(self, client: Any) -> None:
        """Test POST request with missing parameters"""
        url = reverse("sanatorio_allende:api_patients")
        data = {"name": "Test Patient"}  # Missing docid and password
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert "name, docid, and password are required" in response_data["error"]

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_post_create_patient_already_exists(
        self, mock_post: Any, client: Any, patient: Any
    ) -> None:
        """Test POST request when patient with same docid already exists"""
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {"Access_token": "token", "Error": ""},
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_patients")
        data = {
            "name": "Different Name",
            "id_paciente": "99999",
            "docid": patient.docid,  # Same docid as existing patient
            "password": "testpass789",
        }
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert "Patient already exists with this document ID" in response_data["error"]

    @pytest.mark.django_db
    def test_delete_patient_success(self, client: Any, patient: Any) -> None:
        """Test successful DELETE request to delete patient"""
        url = reverse("sanatorio_allende:api_patients")
        data = {"patient_id": patient.id}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert "Patient deleted successfully" in response_data["message"]

        # Verify the patient was actually deleted
        with pytest.raises(PacienteAllende.DoesNotExist):
            PacienteAllende.objects.get(id=patient.id)

    @pytest.mark.django_db
    def test_delete_patient_missing_patient_id(self, client: Any) -> None:
        """Test DELETE request without patient_id parameter"""
        url = reverse("sanatorio_allende:api_patients")
        data: dict = {}  # Missing patient_id
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert "patient_id is required" in response_data["error"]

    @pytest.mark.django_db
    def test_delete_patient_not_found(self, client: Any) -> None:
        """Test DELETE request with non-existent patient_id"""
        url = reverse("sanatorio_allende:api_patients")
        data = {"patient_id": 999}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 404
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert "Patient not found" in response_data["error"]

    @pytest.mark.django_db
    def test_delete_patient_for_other_user(
        self, evil_client: Any, patient: Any
    ) -> None:
        """Test DELETE request for patient belonging to another user"""
        url = reverse("sanatorio_allende:api_patients")
        data = {"patient_id": patient.id}
        response = evil_client.delete(
            url, json.dumps(data), content_type="application/json"
        )

        assert response.status_code == 404


def valid_allende_credentials() -> Any:
    """Patches Allende's login so any DNI and password are accepted"""
    response = MagicMock(status_code=200)
    response.json.return_value = {"Access_token": "token", "Error": ""}
    return patch("sanatorio_allende.allende_api.requests.post", return_value=response)


def get_selected_patient_id(client: Any) -> Any:
    response = client.get(reverse("sanatorio_allende:api_patients"))
    assert response.status_code == 200
    return json.loads(response.content)["selected_patient_id"]


def select_patient(client: Any, patient_id: Any) -> Any:
    return client.put(
        reverse("sanatorio_allende:api_selected_patient"),
        json.dumps({"patient_id": patient_id}),
        content_type="application/json",
    )


def create_patient(client: Any, docid: str) -> Any:
    with valid_allende_credentials():
        response = client.post(
            reverse("sanatorio_allende:api_patients"),
            json.dumps({"name": "Nuevo", "docid": docid, "password": "secret"}),
            content_type="application/json",
        )
    assert response.status_code == 200
    return json.loads(response.content)["patient_id"]


class TestSelectedPatient:
    """The patient the app works on is kept per user, so it survives a login"""

    @pytest.mark.django_db
    def test_a_new_account_has_no_patients_and_no_selection(self, client: Any) -> None:
        response = client.get(reverse("sanatorio_allende:api_patients"))

        data = json.loads(response.content)
        assert data["patients"] == []
        assert data["selected_patient_id"] is None

    @pytest.mark.django_db
    def test_the_first_patient_added_becomes_the_selected_one(
        self, client: Any
    ) -> None:
        first = create_patient(client, "11111111")
        create_patient(client, "22222222")

        assert get_selected_patient_id(client) == first

    @pytest.mark.django_db
    def test_selecting_a_patient_is_remembered(self, client: Any, patient: Any) -> None:
        response = select_patient(client, patient.id)

        assert response.status_code == 200
        assert json.loads(response.content)["selected_patient_id"] == patient.id
        assert get_selected_patient_id(client) == patient.id

    @pytest.mark.django_db
    def test_selecting_another_patient_replaces_the_selection(
        self, client: Any, patient: Any
    ) -> None:
        other = create_patient(client, "33333333")
        select_patient(client, patient.id)

        select_patient(client, other)

        assert get_selected_patient_id(client) == other

    @pytest.mark.django_db
    def test_selecting_nobody_clears_the_selection(
        self, client: Any, patient: Any
    ) -> None:
        select_patient(client, patient.id)

        response = select_patient(client, None)

        assert response.status_code == 200
        assert get_selected_patient_id(client) is None

    @pytest.mark.django_db
    def test_deleting_the_selected_patient_clears_the_selection(
        self, client: Any, patient: Any
    ) -> None:
        select_patient(client, patient.id)

        client.delete(
            reverse("sanatorio_allende:api_patients"),
            json.dumps({"patient_id": patient.id}),
            content_type="application/json",
        )

        assert get_selected_patient_id(client) is None

    @pytest.mark.django_db
    def test_cannot_select_another_users_patient(
        self, evil_client: Any, patient: Any
    ) -> None:
        response = select_patient(evil_client, patient.id)

        assert response.status_code == 404
        assert get_selected_patient_id(evil_client) is None

    @pytest.mark.django_db
    def test_each_user_has_their_own_selection(
        self, client: Any, evil_client: Any, patient: Any
    ) -> None:
        select_patient(client, patient.id)

        assert get_selected_patient_id(evil_client) is None

    @pytest.mark.django_db
    def test_rejects_a_body_without_patient_id(self, client: Any) -> None:
        response = client.put(
            reverse("sanatorio_allende:api_selected_patient"),
            json.dumps({}),
            content_type="application/json",
        )

        assert response.status_code == 400

    @pytest.mark.django_db
    def test_rejects_invalid_json(self, client: Any) -> None:
        response = client.put(
            reverse("sanatorio_allende:api_selected_patient"),
            "not json",
            content_type="application/json",
        )

        assert response.status_code == 400


class TestConfirmAppointmentView:
    """Test cases for ConfirmAppointmentView"""

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_post_confirm_appointment_success(
        self, mock_post: Any, client: Any, best_appointment_found: Any
    ) -> None:
        """Test successful POST request to confirm an appointment"""
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {"Entidad": {"Id": TEST_CONFIRMED_ID_TURNO}},
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert response_data["message"] == "Appointment confirmed successfully"

        # Verify the appointment was marked as confirmed
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.confirmed is True
        assert best_appointment_found.confirmed_at is not None
        assert best_appointment_found.confirmed_id_turno == TEST_CONFIRMED_ID_TURNO

        # Verify the correct data was sent to the Allende API
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert (
            call_args[0][0]
            == "https://miportal.sanatorioallende.com/backend/api/turnos/Asignar"
        )
        assert (
            call_args[1]["headers"]["authorization"]
            == best_appointment_found.patient.token
        )

    @pytest.mark.django_db
    def test_post_confirm_appointment_invalid_json(self, client: Any) -> None:
        """Test POST request with invalid JSON"""
        url = reverse("sanatorio_allende:api_appointment")
        response = client.post(url, "invalid json", content_type="application/json")

        assert response.status_code == 400
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert response_data["error"] == "Invalid JSON"

    @pytest.mark.django_db
    def test_post_confirm_appointment_not_found(self, client: Any) -> None:
        """Test POST request with non-existent appointment_id"""
        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": 999}
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 404

    @pytest.mark.django_db
    def test_post_confirm_appointment_already_confirmed(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test POST request for an appointment that is already confirmed"""
        # Mark the appointment as already confirmed
        best_appointment_found.confirmed = True
        best_appointment_found.confirmed_at = timezone.now()
        best_appointment_found.save()

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert data["error"] == "Appointment is already confirmed"

    @pytest.mark.django_db
    def test_post_confirm_appointment_unauthorized(
        self, client: Any, best_appointment_found: Any, fake_allende: FakeAllende
    ) -> None:
        """Test POST request when Allende rejects both the token and a new login"""
        fake_allende.password = "changed-in-the-portal"

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 401
        data = json.loads(response.content)
        assert data["success"] is False
        assert data["error"] == "Unauthorized - please re-authenticate"

        # Verify the appointment was not marked as confirmed
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.confirmed is False
        assert best_appointment_found.confirmed_at is None

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_post_confirm_appointment_for_other_user(
        self, mock_post: Any, evil_client: Any, best_appointment_found: Any
    ) -> None:
        """Another user's appointment is never booked, not even attempted"""
        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = evil_client.post(
            url, json.dumps(data), content_type="application/json"
        )

        assert response.status_code == 401
        mock_post.assert_not_called()
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.confirmed is False

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_post_confirm_appointment_verify_appointment_data_structure(
        self, mock_post: Any, client: Any, best_appointment_found: Any
    ) -> None:
        """Test that the appointment data structure sent to Allende API is correct"""
        # Mock the successful response from the Allende API
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {"Entidad": {"Id": TEST_CONFIRMED_ID_TURNO}},
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200

        # Verify the appointment data structure sent to Allende API
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        appointment_data = call_args[1]["json"]

        assert appointment_data == {
            "CriterioBusquedaDto": {
                "IdPaciente": TEST_PATIENT_ID,
                "IdServicio": TEST_SERVICIO_ID,
                "IdSucursal": TEST_SUCURSAL_ID,
                "IdRecurso": TEST_RECURSO_ID,
                "IdEspecialidad": TEST_ESPECIALIDAD_ID,
                "ControlarEdad": False,
                "IdTipoDeTurno": TEST_TIPO_TURNO_ID,
                "IdFinanciador": TEST_FINANCIADOR_ID,
                "IdTipoRecurso": TEST_TIPO_RECURSO_ID,
                "IdPlan": TEST_PLAN_ID,
                "Prestaciones": [
                    {
                        "IdPrestacion": TEST_PRESTACION_ID,
                        "IdItemSolicitudEstudios": 0,
                    }
                ],
            },
            "TurnoElegidoDto": {
                "Fecha": timezone.localtime(best_appointment_found.datetime).strftime(
                    "%Y-%m-%dT00:00:00"
                ),
                "Hora": timezone.localtime(best_appointment_found.datetime).strftime(
                    "%H:%M"
                ),
                "IdItemDePlantilla": TEST_ITEM_PLANTILLA_ID,
                "IdPlantillaTurno": TEST_PLANTILLA_TURNO_ID,
                "IdSucursal": TEST_SUCURSAL_ID,
                "DuracionIndividual": TEST_DURACION_INDIVIDUAL,
                "RequisitoAdministrativoAlOtorgar": "DNI\nCredencial Financiador\n AUTORIZACION: Con autorización online",
            },
            "Observaciones": None,
        }


class TestAppointmentViewDelete:
    """Test cases for AppointmentView delete endpoint"""

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_delete_appointment_success(
        self, mock_post: Any, client: Any, best_appointment_found: Any
    ) -> None:
        """Test successful DELETE request to cancel an appointment"""
        # Mark the appointment as confirmed first
        best_appointment_found.confirmed = True
        best_appointment_found.confirmed_at = timezone.now()
        best_appointment_found.confirmed_id_turno = "12345"
        best_appointment_found.save()

        # Mock the successful response from the Allende API
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {
                    "IsOk": True,
                    "Message": "Turno cancelado exitosamente",
                    "HasWarnings": False,
                    "WarningMessage": "",
                    "IdEntidadValidada": 0,
                },
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        response_data = json.loads(response.content)
        assert response_data["success"] is True
        assert response_data["message"] == "Appointment cancelled successfully"

        # Verify the appointment was marked as not confirmed
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.confirmed is False
        assert best_appointment_found.confirmed_at is None
        assert best_appointment_found.confirmed_id_turno is None

        # Verify the correct data was sent to the Allende API
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert (
            call_args[0][0]
            == "https://miportal.sanatorioallende.com/backend/api/turnos/CancelarTurno"
        )
        assert (
            call_args[1]["headers"]["authorization"]
            == best_appointment_found.patient.token
        )
        assert call_args[1]["json"]["IdTurno"] == 12345

    @pytest.mark.django_db
    def test_delete_appointment_invalid_json(self, client: Any) -> None:
        """Test DELETE request with invalid JSON"""
        url = reverse("sanatorio_allende:api_appointment")
        response = client.delete(url, "invalid json", content_type="application/json")

        assert response.status_code == 400
        response_data = json.loads(response.content)
        assert response_data["success"] is False
        assert response_data["error"] == "Invalid JSON"

    @pytest.mark.django_db
    def test_delete_appointment_not_found(self, client: Any) -> None:
        """Test DELETE request with non-existent appointment_id"""
        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": 999}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 404

    @pytest.mark.django_db
    def test_delete_appointment_not_confirmed(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        """Test DELETE request for an appointment that is not confirmed"""
        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert data["error"] == "Appointment is not confirmed"

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_delete_appointment_for_other_user(
        self, mock_post: Any, evil_client: Any, best_appointment_found: Any
    ) -> None:
        """Another user can't cancel a patient's booking, even when Allende would accept it"""
        best_appointment_found.confirmed = True
        best_appointment_found.confirmed_at = timezone.now()
        best_appointment_found.confirmed_id_turno = "12345"
        best_appointment_found.save()
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {
                "IsOk": True,
                "Message": "Turno cancelado exitosamente",
                "HasWarnings": False,
                "WarningMessage": "",
                "IdEntidadValidada": 0,
            },
        )

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = evil_client.delete(
            url, json.dumps(data), content_type="application/json"
        )

        assert response.status_code == 401
        mock_post.assert_not_called()
        best_appointment_found.refresh_from_db()
        assert best_appointment_found.confirmed is True

    @pytest.mark.django_db
    def test_delete_appointment_unauthorized(
        self, client: Any, best_appointment_found: Any, fake_allende: FakeAllende
    ) -> None:
        """Test DELETE request when Allende rejects both the token and a new login"""
        # Mark the appointment as confirmed first
        best_appointment_found.confirmed = True
        best_appointment_found.confirmed_at = timezone.now()
        best_appointment_found.confirmed_id_turno = "12345"
        best_appointment_found.save()

        fake_allende.password = "changed-in-the-portal"

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 401
        data = json.loads(response.content)
        assert data["success"] is False
        assert data["error"] == "Unauthorized - please re-authenticate"

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_delete_appointment_api_error(
        self, mock_post: Any, client: Any, best_appointment_found: Any
    ) -> None:
        """Test DELETE request when the Allende API returns an error"""
        # Mark the appointment as confirmed first
        best_appointment_found.confirmed = True
        best_appointment_found.confirmed_at = timezone.now()
        best_appointment_found.confirmed_id_turno = "12345"
        best_appointment_found.save()

        # Mock the error response from the Allende API
        mock_response = type(
            "MockResponse",
            (),
            {
                "status_code": 200,
                "json": lambda self: {
                    "IsOk": False,
                    "Message": "No se puede cancelar el turno",
                    "HasWarnings": False,
                    "WarningMessage": "",
                    "IdEntidadValidada": 0,
                },
            },
        )()
        mock_post.return_value = mock_response

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        data = json.loads(response.content)
        assert data["success"] is False
        assert data["error"] == "No se puede cancelar el turno"

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_delete_appointment_exception(
        self, mock_post: Any, client: Any, best_appointment_found: Any
    ) -> None:
        """Test DELETE request when the Allende API raises an exception"""
        # Mark the appointment as confirmed first
        best_appointment_found.confirmed = True
        best_appointment_found.confirmed_at = timezone.now()
        best_appointment_found.confirmed_id_turno = "12345"
        best_appointment_found.save()

        # Mock an exception from the Allende API
        mock_post.side_effect = requests.RequestException("Network error")

        url = reverse("sanatorio_allende:api_appointment")
        data = {"appointment_id": best_appointment_found.id}
        response = client.delete(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 503
        data = json.loads(response.content)
        assert data["success"] is False
        assert data["error"] == "Network error - please try again later"


SPECIALTY_SEARCH_REQUEST = {
    "id_servicio": TEST_SERVICIO_ID,
    "id_sucursal": TEST_SUCURSAL_ID,
    "id_especialidad": TEST_ESPECIALIDAD_ID,
    "id_prestacion": TEST_PRESTACION_ID,
    "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
    "nombre_tipo_prestacion": "CONSULTA",
    "servicio": "TRAUMATOLOGIA",
    "sucursal": "CERRO",
    "especialidad": "TRAUMATOLOGIA",
}


class TestSpecialtySearchViews:
    """Searching any doctor of a specialty, end to end through the API"""

    @pytest.mark.django_db
    def test_create_search_without_a_doctor(self, client: Any, patient: Any) -> None:
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {**SPECIALTY_SEARCH_REQUEST, "patient_id": patient.id}

        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 200
        created = FindAppointment.objects.get(id=response.json()["appointment_id"])
        assert created.is_specialty_search
        assert created.id_recurso is None
        assert created.id_tipo_recurso is None
        assert created.doctor_name == ""
        assert created.especialidad == "TRAUMATOLOGIA"
        assert created.active is True

    @pytest.mark.django_db
    def test_doctor_without_its_resource_type_is_rejected(
        self, client: Any, patient: Any
    ) -> None:
        url = reverse("sanatorio_allende:api_find_appointments")
        data = {
            **SPECIALTY_SEARCH_REQUEST,
            "patient_id": patient.id,
            "id_recurso": TEST_RECURSO_ID,
        }

        response = client.post(url, json.dumps(data), content_type="application/json")

        assert response.status_code == 400
        assert not FindAppointment.objects.exists()

    @pytest.mark.django_db
    def test_list_searches_shows_a_specialty_search_without_doctor(
        self, client: Any, patient: Any, specialty_find_appointment: Any
    ) -> None:
        url = reverse("sanatorio_allende:api_find_appointments")

        response = client.get(url, {"patient_id": patient.id})

        [search] = response.json()["appointments"]
        assert search["name"] == ""
        assert search["doctor_id"] is None
        assert search["especialidad"] == "TRAUMATOLOGIA"

    @pytest.mark.django_db
    def test_found_appointment_shows_the_doctor_who_has_it(
        self, client: Any, patient: Any, specialty_find_appointment: Any
    ) -> None:
        BestAppointmentFound.objects.create(
            appointment_wanted=specialty_find_appointment,
            patient=patient,
            datetime=timezone.now() + timedelta(days=3),
            id_recurso=777,
            id_tipo_recurso=1,
            doctor_name="DRA. TRAUMA",
        )
        url = reverse("sanatorio_allende:api_best_appointments")

        response = client.get(url, {"patient_id": patient.id})

        [found] = response.json()["best_appointments"]
        assert found["doctor_name"] == "DRA. TRAUMA"
        assert found["especialidad"] == "TRAUMATOLOGIA"

    @pytest.mark.django_db
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_booking_goes_to_the_doctor_who_has_the_appointment(
        self,
        mock_post: Any,
        client: Any,
        patient: Any,
        specialty_find_appointment: Any,
    ) -> None:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "Entidad": {"Id": TEST_CONFIRMED_ID_TURNO}
        }
        found = BestAppointmentFound.objects.create(
            appointment_wanted=specialty_find_appointment,
            patient=patient,
            datetime=timezone.now() + timedelta(days=3),
            id_recurso=777,
            id_tipo_recurso=1,
            doctor_name="DRA. TRAUMA",
        )
        url = reverse("sanatorio_allende:api_appointment")

        response = client.post(
            url,
            json.dumps({"appointment_id": found.id}),
            content_type="application/json",
        )

        assert response.status_code == 200
        criteria = mock_post.call_args[1]["json"]["CriterioBusquedaDto"]
        assert criteria["IdRecurso"] == 777
        assert criteria["IdTipoRecurso"] == 1
        assert criteria["IdEspecialidad"] == TEST_ESPECIALIDAD_ID


class TestEditFindAppointment:
    """Changing the appointment type and timeframe of an existing search"""

    @staticmethod
    def patch(client: Any, data: dict) -> Any:
        return client.patch(
            reverse("sanatorio_allende:api_find_appointments"),
            json.dumps(data),
            content_type="application/json",
        )

    @pytest.mark.django_db
    def test_list_gives_what_the_edit_form_needs(
        self, client: Any, patient: Any, find_appointment: Any
    ) -> None:
        response = client.get(
            reverse("sanatorio_allende:api_find_appointments"),
            {"patient_id": patient.id},
        )

        [search] = response.json()["appointments"]
        assert search["id_prestacion"] == TEST_PRESTACION_ID
        assert search["id_especialidad"] == TEST_ESPECIALIDAD_ID
        assert search["id_servicio"] == TEST_SERVICIO_ID
        assert search["id_sucursal"] == TEST_SUCURSAL_ID

    @pytest.mark.django_db
    def test_change_timeframe_keeps_the_appointments_found(
        self, client: Any, find_appointment: Any, best_appointment_found: Any
    ) -> None:
        response = self.patch(
            client,
            {"appointment_id": find_appointment.id, "desired_timeframe": "1 week"},
        )

        assert response.status_code == 200
        find_appointment.refresh_from_db()
        assert find_appointment.desired_timeframe == "1 week"
        assert find_appointment.active is True
        assert BestAppointmentFound.objects.filter(
            id=best_appointment_found.id
        ).exists()

    @pytest.mark.django_db
    def test_change_appointment_type_drops_the_appointments_found_for_the_old_one(
        self,
        client: Any,
        patient: Any,
        find_appointment: Any,
        best_appointment_found: Any,
    ) -> None:
        confirmed = BestAppointmentFound.objects.create(
            appointment_wanted=find_appointment,
            patient=patient,
            datetime=timezone.now() + timedelta(days=4),
            confirmed=True,
            confirmed_id_turno=TEST_CONFIRMED_ID_TURNO,
            **TEST_DOCTOR_FIELDS,
        )

        response = self.patch(
            client,
            {
                "appointment_id": find_appointment.id,
                "id_prestacion": 6605,
                "id_tipo_prestacion": 1,
                "nombre_tipo_prestacion": "CONSULTA TELEMEDICINA",
            },
        )

        assert response.status_code == 200
        find_appointment.refresh_from_db()
        assert find_appointment.id_prestacion == 6605
        assert find_appointment.id_tipo_prestacion == 1
        assert find_appointment.nombre_tipo_prestacion == "CONSULTA TELEMEDICINA"
        assert not BestAppointmentFound.objects.filter(
            id=best_appointment_found.id
        ).exists()
        # A booked appointment is real at Allende and can still be cancelled
        assert BestAppointmentFound.objects.filter(id=confirmed.id).exists()

    @pytest.mark.django_db
    def test_same_appointment_type_keeps_the_appointments_found(
        self, client: Any, find_appointment: Any, best_appointment_found: Any
    ) -> None:
        response = self.patch(
            client,
            {
                "appointment_id": find_appointment.id,
                "id_prestacion": TEST_PRESTACION_ID,
                "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
                "nombre_tipo_prestacion": "CONSULTA",
                "desired_timeframe": "3 weeks",
            },
        )

        assert response.status_code == 200
        assert BestAppointmentFound.objects.filter(
            id=best_appointment_found.id
        ).exists()

    @pytest.mark.django_db
    def test_unknown_timeframe_is_rejected(
        self, client: Any, find_appointment: Any
    ) -> None:
        response = self.patch(
            client,
            {"appointment_id": find_appointment.id, "desired_timeframe": "someday"},
        )

        assert response.status_code == 400
        find_appointment.refresh_from_db()
        assert find_appointment.desired_timeframe == "2 weeks"

    @pytest.mark.django_db
    def test_partial_appointment_type_is_rejected(
        self, client: Any, find_appointment: Any
    ) -> None:
        response = self.patch(
            client, {"appointment_id": find_appointment.id, "id_prestacion": 6605}
        )

        assert response.status_code == 400
        find_appointment.refresh_from_db()
        assert find_appointment.id_prestacion == TEST_PRESTACION_ID

    @pytest.mark.django_db
    def test_other_users_search_cannot_be_edited(
        self, evil_client: Any, find_appointment: Any
    ) -> None:
        response = self.patch(
            evil_client,
            {"appointment_id": find_appointment.id, "desired_timeframe": "1 week"},
        )

        assert response.status_code == 401
        find_appointment.refresh_from_db()
        assert find_appointment.desired_timeframe == "2 weeks"


class TestEditPatient:
    """Changing a patient's Allende login"""

    URL = "sanatorio_allende:api_patients"

    def edit(self, client: Any, data: dict) -> Any:
        return client.patch(
            reverse(self.URL), json.dumps(data), content_type="application/json"
        )

    @pytest.mark.django_db
    def test_list_never_shows_the_password(self, client: Any, patient: Any) -> None:
        [listed] = client.get(reverse(self.URL)).json()["patients"]

        assert patient.password not in json.dumps(listed)

    @pytest.mark.django_db
    @patch("sanatorio_allende.views.Allende.validate_credentials")
    def test_change_password_checks_it_with_allende_and_drops_the_old_token(
        self, mock_validate: Any, client: Any, patient: Any
    ) -> None:
        mock_validate.return_value = True

        response = self.edit(client, {"patient_id": patient.id, "password": "new-pass"})

        assert response.status_code == 200
        mock_validate.assert_called_once_with(dni=patient.docid, password="new-pass")
        patient.refresh_from_db()
        assert patient.password == "new-pass"
        # The job logs in again with the new credentials
        assert patient.token is None

    @pytest.mark.django_db
    @patch("sanatorio_allende.views.Allende.validate_credentials")
    def test_change_dni_is_checked_with_the_stored_password(
        self, mock_validate: Any, client: Any, patient: Any
    ) -> None:
        mock_validate.return_value = True

        response = self.edit(client, {"patient_id": patient.id, "docid": "87654321"})

        assert response.status_code == 200
        mock_validate.assert_called_once_with(
            dni="87654321", password=TEST_PATIENT_PASSWORD
        )
        patient.refresh_from_db()
        assert patient.docid == "87654321"
        assert patient.token is None

    @pytest.mark.django_db
    @patch("sanatorio_allende.views.Allende.validate_credentials")
    def test_credentials_allende_rejects_are_not_saved(
        self, mock_validate: Any, client: Any, patient: Any
    ) -> None:
        mock_validate.return_value = False

        response = self.edit(
            client, {"patient_id": patient.id, "password": "wrong-pass"}
        )

        assert response.status_code == 400
        patient.refresh_from_db()
        assert patient.password == TEST_PATIENT_PASSWORD
        assert patient.token == "test_auth_token_123"

    @pytest.mark.django_db
    @patch("sanatorio_allende.views.Allende.validate_credentials")
    def test_dni_of_another_patient_is_rejected(
        self, mock_validate: Any, client: Any, patient: Any, user: Any
    ) -> None:
        PacienteAllende.objects.create(
            user=user, name="Otro", docid="11111111", password="x"
        )
        mock_validate.return_value = True

        response = self.edit(client, {"patient_id": patient.id, "docid": "11111111"})

        assert response.status_code == 400
        patient.refresh_from_db()
        assert patient.docid == "12345678"

    @pytest.mark.django_db
    def test_other_users_patient_cannot_be_edited(
        self, evil_client: Any, patient: Any
    ) -> None:
        response = self.edit(
            evil_client, {"patient_id": patient.id, "password": "hijacked"}
        )

        assert response.status_code == 404
        patient.refresh_from_db()
        assert patient.password != "hijacked"


def routed_post(allende_booking: dict) -> Any:
    """Stands in for requests.post: only Allende's booking endpoint is expected"""

    def post(url: str, **kwargs: Any) -> MagicMock:
        if not url.endswith("turnos/Asignar"):
            raise AssertionError(f"Unexpected POST to {url}")
        response = MagicMock()
        response.status_code = 200
        response.ok = True
        response.json.return_value = allende_booking
        return response

    return post


class TestBookFromNotification:
    """The Reservar button in a push notification books with just its link"""

    @staticmethod
    def book(token: str) -> Any:
        # No login: the service worker calls the link on its own
        return Client().post(
            reverse("sanatorio_allende:api_book_from_notification", args=[token])
        )

    @pytest.fixture
    def notified_appointment(self, best_appointment_found: Any, patient: Any) -> Any:
        best_appointment_found.booking_token = "secret-booking-token"
        best_appointment_found.booking_token_created_at = timezone.now()
        best_appointment_found.save(
            update_fields=["booking_token", "booking_token_created_at"]
        )
        return best_appointment_found

    @staticmethod
    def assert_link_refused(response: Any) -> None:
        """Refused with a reason the service worker can show in a notification"""
        assert response.status_code in (404, 410)
        assert response.json()["error"]

    @pytest.mark.django_db
    def test_books_the_appointment(self, notified_appointment: Any) -> None:
        post = routed_post({"Entidad": {"Id": TEST_CONFIRMED_ID_TURNO}})
        with patch("requests.post", side_effect=post):
            response = self.book("secret-booking-token")

        assert response.status_code == 200
        notified_appointment.refresh_from_db()
        assert notified_appointment.confirmed is True
        assert notified_appointment.confirmed_id_turno == TEST_CONFIRMED_ID_TURNO

    @pytest.mark.django_db
    def test_rejected_booking_is_not_confirmed(self, notified_appointment: Any) -> None:
        post = routed_post({"IsOk": False, "Message": "El turno ya fue asignado"})
        with patch("requests.post", side_effect=post):
            response = self.book("secret-booking-token")

        assert response.status_code == 400
        notified_appointment.refresh_from_db()
        assert notified_appointment.confirmed is False

    @pytest.mark.django_db
    def test_unknown_link_books_nothing(self, notified_appointment: Any) -> None:
        with patch("requests.post") as mock_post:
            response = self.book("guessed-token")

        self.assert_link_refused(response)
        mock_post.assert_not_called()

    @pytest.mark.django_db
    def test_link_books_only_once(
        self, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        assert self.book("secret-booking-token").status_code == 200

        self.assert_link_refused(self.book("secret-booking-token"))
        assert fake_allende.bookings == 1

    @pytest.mark.django_db
    def test_link_does_not_book_after_booking_from_the_app(
        self, client: Any, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        client.post(
            reverse("sanatorio_allende:api_appointment"),
            json.dumps({"appointment_id": notified_appointment.id}),
            content_type="application/json",
        )

        self.assert_link_refused(self.book("secret-booking-token"))
        assert fake_allende.bookings == 1

    @pytest.mark.django_db
    def test_link_does_not_book_again_after_cancelling(
        self, client: Any, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        self.book("secret-booking-token")
        cancel = client.delete(
            reverse("sanatorio_allende:api_appointment"),
            json.dumps({"appointment_id": notified_appointment.id}),
            content_type="application/json",
        )
        assert cancel.status_code == 200

        self.assert_link_refused(self.book("secret-booking-token"))
        assert fake_allende.bookings == 1

    @pytest.mark.django_db
    def test_link_does_not_book_a_past_appointment(
        self, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        notified_appointment.datetime = timezone.now() - timedelta(hours=1)
        notified_appointment.save(update_fields=["datetime"])

        self.assert_link_refused(self.book("secret-booking-token"))
        assert fake_allende.bookings == 0

    @pytest.mark.django_db
    def test_link_does_not_book_a_dismissed_appointment(
        self, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        notified_appointment.not_interested = True
        notified_appointment.save(update_fields=["not_interested"])

        self.assert_link_refused(self.book("secret-booking-token"))
        assert fake_allende.bookings == 0

    @pytest.mark.django_db
    def test_link_does_not_book_an_already_booked_appointment(
        self, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        notified_appointment.confirmed = True
        notified_appointment.save(update_fields=["confirmed"])

        response = self.book("secret-booking-token")

        assert response.status_code == 400
        assert fake_allende.bookings == 0

    @pytest.mark.django_db
    def test_old_link_expires(
        self, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        notified_appointment.booking_token_created_at = (
            timezone.now() - settings.BOOKING_LINK_TTL - timedelta(minutes=1)
        )
        notified_appointment.save(update_fields=["booking_token_created_at"])

        self.assert_link_refused(self.book("secret-booking-token"))
        assert fake_allende.bookings == 0

    @pytest.mark.django_db
    def test_link_made_before_links_expired_does_not_book(
        self, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        """Tokens from before the lifetime existed have no age, so are not trusted"""
        notified_appointment.booking_token_created_at = None
        notified_appointment.save(update_fields=["booking_token_created_at"])

        self.assert_link_refused(self.book("secret-booking-token"))
        assert fake_allende.bookings == 0

    @pytest.mark.django_db
    def test_link_just_inside_its_lifetime_still_books(
        self, notified_appointment: Any, fake_allende: FakeAllende
    ) -> None:
        notified_appointment.booking_token_created_at = (
            timezone.now() - settings.BOOKING_LINK_TTL + timedelta(minutes=1)
        )
        notified_appointment.save(update_fields=["booking_token_created_at"])

        assert self.book("secret-booking-token").status_code == 200
        assert fake_allende.bookings == 1

    @pytest.mark.django_db
    def test_only_post_books(self, notified_appointment: Any) -> None:
        response = Client().get(
            reverse(
                "sanatorio_allende:api_book_from_notification",
                args=["secret-booking-token"],
            )
        )

        assert response.status_code == 405

    def test_link_is_reachable_without_an_auth0_login(self) -> None:
        link = reverse(
            "sanatorio_allende:api_book_from_notification", args=["any-token"]
        )

        assert is_public_path(link)
        # The app's own booking endpoint still needs the login
        assert not is_public_path(reverse("sanatorio_allende:api_appointment"))


class TestPushSubscriptions:
    """Each browser where the user turns on notifications"""

    SUBSCRIPTION = {
        "endpoint": "https://fcm.googleapis.com/fcm/send/abc123",
        "keys": {"p256dh": "BPublicKeyOfTheBrowser", "auth": "authSecret"},
    }

    @staticmethod
    def send(client: Any, method: str, data: dict) -> Any:
        return getattr(client, method)(
            reverse("sanatorio_allende:api_push_subscriptions"),
            json.dumps(data),
            content_type="application/json",
        )

    @pytest.mark.django_db
    @override_settings(VAPID_PUBLIC_KEY="BPublicVapidKey")
    def test_config_gives_the_public_key_to_subscribe_with(self, client: Any) -> None:
        config = client.get(reverse("sanatorio_allende:api_push_config")).json()

        assert config["public_key"] == "BPublicVapidKey"

    @pytest.mark.django_db
    @override_settings(VAPID_PUBLIC_KEY="")
    def test_config_says_when_push_is_not_set_up(self, client: Any) -> None:
        config = client.get(reverse("sanatorio_allende:api_push_config")).json()

        assert config["public_key"] is None

    @pytest.mark.django_db
    def test_subscribe_saves_the_browser_for_the_user(
        self, client: Any, user: Any
    ) -> None:
        response = self.send(client, "post", self.SUBSCRIPTION)

        assert response.status_code == 200
        saved = PushSubscription.objects.get()
        assert saved.user == user
        assert saved.endpoint == self.SUBSCRIPTION["endpoint"]
        assert saved.p256dh == "BPublicKeyOfTheBrowser"
        assert saved.auth == "authSecret"

    @pytest.mark.django_db
    def test_subscribing_again_updates_instead_of_duplicating(
        self, client: Any, evil_client: Any, user: Any
    ) -> None:
        """The same browser after another login belongs to whoever is now in"""
        self.send(evil_client, "post", self.SUBSCRIPTION)
        renewed = {**self.SUBSCRIPTION, "keys": {"p256dh": "BNew", "auth": "new"}}

        self.send(client, "post", renewed)

        saved = PushSubscription.objects.get()
        assert saved.user == user
        assert saved.p256dh == "BNew"

    @pytest.mark.django_db
    def test_incomplete_subscription_is_rejected(self, client: Any) -> None:
        response = self.send(
            client, "post", {"endpoint": "https://fcm.googleapis.com/x", "keys": {}}
        )

        assert response.status_code == 400
        assert not PushSubscription.objects.exists()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "endpoint",
        [
            "https://fcm.googleapis.com/fcm/send/abc",
            "https://updates.push.services.mozilla.com/wpush/v2/abc",
            "https://wns2-by3p.notify.windows.com/w/?token=abc",
            "https://web.push.apple.com/abc",
        ],
    )
    def test_subscribe_accepts_the_browsers_push_services(
        self, client: Any, endpoint: str
    ) -> None:
        subscription = {**self.SUBSCRIPTION, "endpoint": endpoint}

        response = self.send(client, "post", subscription)

        assert response.status_code == 200
        assert PushSubscription.objects.get().endpoint == endpoint

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "endpoint",
        [
            # The server would call into its own private network
            "http://backend.railway.internal:8080/admin/",
            "https://backend.railway.internal/",
            # Only push services take notifications
            "https://attacker.example/blackhole",
            "http://fcm.googleapis.com/fcm/send/abc",
            "https://fcm.googleapis.com:8443/fcm/send/abc",
            "https://fcm.googleapis.com.attacker.example/x",
            "https://fcm.googleapis.com@attacker.example/x",
            "https://evilpush.apple.com/x",
            "not a url",
            12345,
        ],
    )
    def test_subscribe_rejects_endpoints_that_are_not_a_push_service(
        self, client: Any, endpoint: Any
    ) -> None:
        subscription = {**self.SUBSCRIPTION, "endpoint": endpoint}

        response = self.send(client, "post", subscription)

        assert response.status_code == 400
        assert not PushSubscription.objects.exists()

    @pytest.mark.django_db
    def test_a_new_browser_past_the_limit_replaces_the_oldest(
        self, client: Any, evil_client: Any, user: Any, evil_user: Any
    ) -> None:
        """So no one can pile up endpoints for every notifier run to call"""
        self.send(evil_client, "post", self.SUBSCRIPTION)
        endpoints = [
            f"https://fcm.googleapis.com/fcm/send/browser-{n}" for n in range(11)
        ]

        for endpoint in endpoints:
            response = self.send(
                client, "post", {**self.SUBSCRIPTION, "endpoint": endpoint}
            )
            assert response.status_code == 200

        kept = set(
            PushSubscription.objects.filter(user=user).values_list(
                "endpoint", flat=True
            )
        )
        assert kept == set(endpoints[1:])
        # Someone else's browsers do not count
        assert PushSubscription.objects.filter(user=evil_user).count() == 1

    @pytest.mark.django_db
    def test_unsubscribe_only_removes_the_users_own(
        self, client: Any, evil_client: Any, user: Any
    ) -> None:
        self.send(client, "post", self.SUBSCRIPTION)

        self.send(evil_client, "delete", {"endpoint": self.SUBSCRIPTION["endpoint"]})
        assert PushSubscription.objects.exists()

        response = self.send(
            client, "delete", {"endpoint": self.SUBSCRIPTION["endpoint"]}
        )
        assert response.status_code == 200
        assert not PushSubscription.objects.exists()

    @pytest.mark.django_db
    @patch("sanatorio_allende.views.send_web_push")
    def test_test_notification_goes_to_the_users_devices(
        self, mock_send: Any, client: Any, user: Any
    ) -> None:
        mock_send.return_value = 2

        with override_settings(VAPID_PRIVATE_KEY="k", VAPID_PUBLIC_KEY="p"):
            response = client.post(reverse("sanatorio_allende:api_push_test"))

        assert response.status_code == 200
        assert mock_send.call_args[0][0] == user
        assert mock_send.call_args[0][1].title == "Se Canceló"
        assert response.json()["sent"] == 2

    @pytest.mark.django_db
    @patch("sanatorio_allende.views.send_web_push")
    def test_test_notification_reports_when_nothing_arrived(
        self, mock_send: Any, client: Any
    ) -> None:
        mock_send.return_value = 0

        with override_settings(VAPID_PRIVATE_KEY="k", VAPID_PUBLIC_KEY="p"):
            response = client.post(reverse("sanatorio_allende:api_push_test"))

        assert response.status_code == 502


class TestCredentialCheckLimits:
    """
    Every patient added or edited is a login at Allende. Unlimited, the app
    would let anyone guess Allende passwords, and Allende may then block the
    server for everyone.
    """

    URL = "sanatorio_allende:api_patients"

    def add_patient(self, client: Any, docid: str, password: str) -> Any:
        return client.post(
            reverse(self.URL),
            json.dumps({"name": "Otro", "docid": docid, "password": password}),
            content_type="application/json",
        )

    def edit_password(self, client: Any, patient: Any, password: str) -> Any:
        return client.patch(
            reverse(self.URL),
            json.dumps({"patient_id": patient.id, "password": password}),
            content_type="application/json",
        )

    @pytest.mark.django_db
    def test_sixth_check_in_an_hour_is_refused_without_asking_allende(
        self, client: Any, fake_allende: FakeAllende
    ) -> None:
        for attempt in range(5):
            response = self.add_patient(client, "87654321", f"guess-{attempt}")
            assert response.json()["error"] == "Invalid credentials"

        response = self.add_patient(client, "87654321", TEST_PATIENT_PASSWORD)

        assert response.status_code == 429
        assert response.json()["error"] == "Too many credential checks"
        assert fake_allende.login_count == 5
        assert not PacienteAllende.objects.exists()

    @pytest.mark.django_db
    def test_editing_a_patient_counts_towards_the_same_limit(
        self, client: Any, patient: Any, fake_allende: FakeAllende
    ) -> None:
        for attempt in range(3):
            self.add_patient(client, "87654321", f"guess-{attempt}")
        for attempt in range(2):
            self.edit_password(client, patient, f"guess-{attempt}")

        response = self.edit_password(client, patient, "another-guess")

        assert response.status_code == 429
        assert fake_allende.login_count == 5

    @pytest.mark.django_db
    def test_each_user_has_their_own_limit(
        self, client: Any, evil_client: Any, fake_allende: FakeAllende
    ) -> None:
        for attempt in range(5):
            self.add_patient(client, "87654321", f"guess-{attempt}")

        response = self.add_patient(evil_client, "11111111", TEST_PATIENT_PASSWORD)

        assert response.status_code == 200

    @pytest.mark.django_db
    def test_eleventh_patient_is_refused_without_asking_allende(
        self, client: Any, user: Any, fake_allende: FakeAllende
    ) -> None:
        for number in range(10):
            PacienteAllende.objects.create(
                user=user, name=f"Paciente {number}", docid=f"{number}", password="x"
            )

        response = self.add_patient(client, "87654321", TEST_PATIENT_PASSWORD)

        assert response.status_code == 400
        assert response.json()["error"] == "Patient limit reached"
        assert fake_allende.login_count == 0
        assert PacienteAllende.objects.filter(user=user).count() == 10


class TestInvalidInput:
    """
    Malformed ids and values are refused with 400 where they come in, instead
    of failing with a 500 deeper down or reaching an Allende URL.
    """

    NEW_SEARCH = {
        "id_servicio": TEST_SERVICIO_ID,
        "id_sucursal": TEST_SUCURSAL_ID,
        "id_recurso": TEST_RECURSO_ID,
        "id_especialidad": TEST_ESPECIALIDAD_ID,
        "id_tipo_recurso": TEST_TIPO_RECURSO_ID,
        "id_prestacion": TEST_PRESTACION_ID,
        "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
        "nombre_tipo_prestacion": "CONSULTA",
    }

    def send(self, client: Any, method: str, url_name: str, data: dict) -> Any:
        return getattr(client, method)(
            reverse(f"sanatorio_allende:{url_name}"),
            json.dumps(data),
            content_type="application/json",
        )

    @pytest.mark.django_db
    @pytest.mark.parametrize("param", ["id_especialidad", "id_servicio", "id_sucursal"])
    def test_appointment_type_ids_must_be_numbers_and_never_reach_allende(
        self, client: Any, patient: Any, fake_allende: FakeAllende, param: str
    ) -> None:
        query = {
            "patient_id": patient.id,
            "id_especialidad": str(TEST_ESPECIALIDAD_ID),
            "id_servicio": str(TEST_SERVICIO_ID),
            "id_sucursal": str(TEST_SUCURSAL_ID),
            param: "1/../../Paciente/ObtenerPorId/1",
        }
        with patch(
            "sanatorio_allende.allende_api.requests.get", side_effect=fake_allende.get
        ) as allende_get:
            response = client.get(
                reverse("sanatorio_allende:api_appointment_types"), query
            )

        assert response.status_code == 400
        assert response.json()["error"] == f"{param} must be an integer"
        allende_get.assert_not_called()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "url_name",
        [
            "api_doctors",
            "api_appointment_types",
            "api_find_appointments",
            "api_best_appointments",
        ],
    )
    def test_patient_id_query_must_be_a_number(
        self, client: Any, patient: Any, url_name: str
    ) -> None:
        response = client.get(
            reverse(f"sanatorio_allende:{url_name}"), {"patient_id": "abc"}
        )

        assert response.status_code == 400
        assert response.json()["error"] == "patient_id must be an integer"

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "field",
        [
            "patient_id",
            "id_servicio",
            "id_sucursal",
            "id_recurso",
            "id_especialidad",
            "id_tipo_recurso",
            "id_prestacion",
            "id_tipo_prestacion",
        ],
    )
    def test_new_search_ids_must_be_numbers(
        self, client: Any, patient: Any, field: str
    ) -> None:
        data = {**self.NEW_SEARCH, "patient_id": patient.id, field: "abc"}

        response = self.send(client, "post", "api_find_appointments", data)

        assert response.status_code == 400
        assert response.json()["error"] == f"{field} must be an integer"
        assert not FindAppointment.objects.exists()

    @pytest.mark.django_db
    def test_new_search_id_too_big_for_the_database_is_refused(
        self, client: Any, patient: Any
    ) -> None:
        data = {**self.NEW_SEARCH, "patient_id": patient.id, "id_servicio": 2**31}

        response = self.send(client, "post", "api_find_appointments", data)

        assert response.status_code == 400
        assert not FindAppointment.objects.exists()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "method,url_name",
        [
            ("patch", "api_find_appointments"),
            ("delete", "api_find_appointments"),
            ("patch", "api_best_appointments"),
            ("post", "api_appointment"),
            ("delete", "api_appointment"),
        ],
    )
    def test_appointment_id_must_be_a_number(
        self, client: Any, method: str, url_name: str
    ) -> None:
        response = self.send(
            client, method, url_name, {"appointment_id": "abc", "active": True}
        )

        assert response.status_code == 400
        assert response.json()["error"] == "appointment_id must be an integer"

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "method,url_name",
        [
            ("patch", "api_patients"),
            ("delete", "api_patients"),
            ("put", "api_selected_patient"),
        ],
    )
    def test_patient_id_body_must_be_a_number(
        self, client: Any, method: str, url_name: str
    ) -> None:
        response = self.send(client, method, url_name, {"patient_id": "abc"})

        assert response.status_code == 400
        assert response.json()["error"] == "patient_id must be an integer"

    @pytest.mark.django_db
    def test_search_edit_appointment_type_ids_must_be_numbers(
        self, client: Any, find_appointment: Any
    ) -> None:
        response = self.send(
            client,
            "patch",
            "api_find_appointments",
            {
                "appointment_id": find_appointment.id,
                "id_prestacion": "abc",
                "id_tipo_prestacion": TEST_TIPO_PRESTACION_ID,
                "nombre_tipo_prestacion": "CONSULTA",
            },
        )

        assert response.status_code == 400
        assert response.json()["error"] == "id_prestacion must be an integer"
        find_appointment.refresh_from_db()
        assert find_appointment.id_prestacion == TEST_PRESTACION_ID

    @pytest.mark.django_db
    def test_search_edit_active_must_be_true_or_false(
        self, client: Any, find_appointment: Any
    ) -> None:
        response = self.send(
            client,
            "patch",
            "api_find_appointments",
            {"appointment_id": find_appointment.id, "active": "maybe"},
        )

        assert response.status_code == 400
        assert response.json()["error"] == "active must be true or false"

    @pytest.mark.django_db
    def test_not_interested_must_be_true_or_false(
        self, client: Any, best_appointment_found: Any
    ) -> None:
        response = self.send(
            client,
            "patch",
            "api_best_appointments",
            {"appointment_id": best_appointment_found.id, "not_interested": "maybe"},
        )

        assert response.status_code == 400
        assert response.json()["error"] == "not_interested must be true or false"
