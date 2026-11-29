from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from sanatorio_allende.allende_api import Allende, AllendeDoctor, UnauthorizedException


def make_response(status_code: int, payload: Any = None) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = payload
    return response


class TestAllendeLogin:
    @patch("sanatorio_allende.allende_api.requests.get")
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_login_success(self, mock_post: Any, mock_get: Any) -> None:
        mock_post.return_value = make_response(
            200, {"Access_token": "abc123", "Error": ""}
        )
        mock_get.return_value = make_response(200, {"IdPaciente": 4242})

        allende = Allende()
        auth_header = allende.login("12345678", "secret")

        assert auth_header == "Bearer abc123"
        assert allende.get_auth_header() == "Bearer abc123"
        assert allende.get_user_id() == "4242"

        token_call = mock_post.call_args
        assert token_call[0][0] == "https://miportal.sanatorioallende.com/backend/Token"
        assert token_call[1]["headers"]["Authorization"].startswith("Basic ")
        assert token_call[1]["json"]["NumeroDocumento"] == "MTIzNDU2Nzg="
        assert token_call[1]["json"]["Grant_type"] == "password"
        assert mock_get.call_args[1]["headers"]["authorization"] == "Bearer abc123"

    @patch("sanatorio_allende.allende_api.requests.post")
    def test_login_invalid_credentials(self, mock_post: Any) -> None:
        mock_post.return_value = make_response(
            400, {"Error": "invalid_grant", "Error_description": "Usuario incorrecto"}
        )

        with pytest.raises(Exception, match="Check username or password"):
            Allende().login("12345678", "wrong")

    @patch("sanatorio_allende.allende_api.requests.post")
    def test_login_error_in_successful_response(self, mock_post: Any) -> None:
        mock_post.return_value = make_response(
            200, {"Access_token": None, "Error": "invalid_grant"}
        )

        assert Allende.validate_credentials("12345678", "wrong") is False

    @patch("sanatorio_allende.allende_api.requests.get")
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_login_skipped_when_token_still_valid(
        self, mock_post: Any, mock_get: Any
    ) -> None:
        mock_get.return_value = make_response(200, {})

        allende = Allende("Bearer still-valid")

        assert allende.login("12345678", "secret") == "Bearer still-valid"
        mock_post.assert_not_called()


FIRST_OF_EACH_DOCTOR_URL = (
    "https://miportal.sanatorioallende.com/backend/api/DisponibilidadDeTurnos/"
    "ObtenerPrimerTurnoAsignableDeCadaRecursoDelServicioParaPortalWebConParticular"
)


class TestFindDoctorWithEarliestAppointment:
    """A specialty search asks Allende for the first slot of every doctor in it"""

    @patch("sanatorio_allende.allende_api.requests.post")
    def test_picks_the_doctor_whose_first_appointment_comes_first(
        self, mock_post: Any
    ) -> None:
        mock_post.return_value = make_response(
            200,
            {
                "PrimerosTurnosDeCadaRecurso": [
                    {
                        "IdRecurso": 10,
                        "IdTipoRecurso": 1,
                        "Recurso": "LATER DOCTOR",
                        "Fecha": "2026-12-10T00:00:00",
                        "Hora": "08:00",
                    },
                    {
                        "IdRecurso": 20,
                        "IdTipoRecurso": 1,
                        "Recurso": " EARLIER DOCTOR ",
                        "Fecha": "2026-12-03T00:00:00",
                        "Hora": "16:30",
                    },
                ]
            },
        )
        criteria = {"IdServicio": 7, "IdRecurso": 0}

        doctor = Allende("Bearer token").find_doctor_with_earliest_appointment(criteria)

        assert doctor == AllendeDoctor(
            id_recurso=20, id_tipo_recurso=1, name="EARLIER DOCTOR"
        )
        assert mock_post.call_args[0][0] == FIRST_OF_EACH_DOCTOR_URL
        assert mock_post.call_args[1]["json"] == criteria
        assert mock_post.call_args[1]["headers"]["authorization"] == "Bearer token"

    @patch("sanatorio_allende.allende_api.requests.post")
    def test_reads_the_first_appointment_fields_when_date_and_time_are_missing(
        self, mock_post: Any
    ) -> None:
        mock_post.return_value = make_response(
            200,
            {
                "PrimerosTurnosDeCadaRecurso": [
                    {
                        "IdRecurso": 10,
                        "IdTipoRecurso": 1,
                        "NombreRecurso": "ONLY DOCTOR",
                        "FechaPrimerTurno": "2026-12-10",
                        "HoraPrimerTurno": "08:00",
                    },
                ]
            },
        )

        doctor = Allende("Bearer token").find_doctor_with_earliest_appointment({})

        assert doctor == AllendeDoctor(
            id_recurso=10, id_tipo_recurso=1, name="ONLY DOCTOR"
        )

    @patch("sanatorio_allende.allende_api.requests.post")
    def test_ignores_doctors_without_a_bookable_time(self, mock_post: Any) -> None:
        """Allende lists doctors that do not take the patient's coverage with no time"""
        mock_post.return_value = make_response(
            200,
            {
                "PrimerosTurnosDeCadaRecurso": [
                    {
                        "IdRecurso": 10,
                        "IdTipoRecurso": 1,
                        "Recurso": "NO TIME",
                        "Fecha": "2026-12-01T00:00:00",
                        "Hora": None,
                        "Atiende": False,
                    },
                    {
                        "IdRecurso": 20,
                        "IdTipoRecurso": 1,
                        "Recurso": "HAS TIME",
                        "Fecha": "2026-12-05T00:00:00",
                        "Hora": "09:00",
                    },
                ]
            },
        )

        doctor = Allende("Bearer token").find_doctor_with_earliest_appointment({})

        assert doctor is not None
        assert doctor.name == "HAS TIME"

    @patch("sanatorio_allende.allende_api.requests.post")
    def test_reads_the_response_allende_actually_sends(self, mock_post: Any) -> None:
        """
        Shape seen from the real API: doctors without appointments come with a
        0001-01-01 date and an empty time, and some dates carry a -03:00 offset.
        """
        no_appointment = {
            "IdRecurso": 33548,
            "IdTipoRecurso": 1,
            "Recurso": "SIN TURNO",
            "IdSucursal": 0,
            "Fecha": "0001-01-01T00:00:00",
            "Hora": "",
            "Atiende": True,
            "IdPlantillaTurno": 0,
            "IdItemDePlantilla": 0,
            "DuracionIndividual": 0,
        }
        mock_post.return_value = make_response(
            200,
            {
                "MensajesValidacion": [],
                "PrimerosTurnosDeCadaRecurso": [
                    no_appointment,
                    {
                        "IdRecurso": 30471,
                        "IdTipoRecurso": 1,
                        "Recurso": "CON OFFSET",
                        "IdSucursal": 1,
                        "Fecha": "2026-12-02T00:00:00-03:00",
                        "Hora": "08:00",
                        "Atiende": True,
                    },
                    {
                        "IdRecurso": 25079,
                        "IdTipoRecurso": 1,
                        "Recurso": "MAS TARDE",
                        "IdSucursal": 1,
                        "Fecha": "2026-12-02T00:00:00",
                        "Hora": "08:45",
                        "Atiende": True,
                    },
                ],
            },
        )

        doctor = Allende("Bearer token").find_doctor_with_earliest_appointment({})

        assert doctor == AllendeDoctor(
            id_recurso=30471, id_tipo_recurso=1, name="CON OFFSET"
        )

    @pytest.mark.parametrize(
        "payload",
        [
            {"PrimerosTurnosDeCadaRecurso": []},
            {"PrimerosTurnosDeCadaRecurso": None},
            None,
        ],
    )
    @patch("sanatorio_allende.allende_api.requests.post")
    def test_no_doctor_when_nobody_has_appointments(
        self, mock_post: Any, payload: Any
    ) -> None:
        mock_post.return_value = make_response(200, payload)

        assert Allende("Bearer token").find_doctor_with_earliest_appointment({}) is None

    @patch("sanatorio_allende.allende_api.requests.post")
    def test_expired_token_raises_unauthorized(self, mock_post: Any) -> None:
        mock_post.return_value = make_response(401)

        with pytest.raises(UnauthorizedException):
            Allende("Bearer expired").find_doctor_with_earliest_appointment({})


def logged_in_allende() -> Allende:
    allende = Allende("Bearer token")
    allende.user_id = "4242"
    return allende


@pytest.mark.parametrize(
    "call_allende",
    [
        pytest.param(lambda: Allende.validate_credentials("1", "pw"), id="token"),
        pytest.param(lambda: Allende().login("1", "pw"), id="login"),
        pytest.param(lambda: Allende.is_authorized("Bearer token"), id="authorized"),
        pytest.param(lambda: logged_in_allende().get_doctors("x"), id="doctors"),
        pytest.param(lambda: logged_in_allende().get_user_data(), id="user-data"),
        pytest.param(lambda: logged_in_allende().book_appointment({}), id="book"),
        pytest.param(lambda: logged_in_allende().cancel_appointment(1), id="cancel"),
        pytest.param(
            lambda: logged_in_allende().search_best_date_appointment({}),
            id="best-date",
        ),
        pytest.param(
            lambda: logged_in_allende().find_doctor_with_earliest_appointment({}),
            id="earliest-doctor",
        ),
        pytest.param(
            lambda: logged_in_allende().get_available_appointment_types("1", "2", "3"),
            id="appointment-types",
        ),
    ],
)
def test_every_call_to_allende_gives_up_after_a_timeout(call_allende: Any) -> None:
    """A hung Allende must not hang the web worker or the cron job"""
    response = make_response(
        200,
        {
            "Access_token": "abc",
            "IdPaciente": 4242,
            "CoberturaPorDefecto": {"IdMutual": 1, "IdPlanMutual": 2},
            "PrimerosTurnosDeCadaRecurso": [],
        },
    )
    with patch(
        "sanatorio_allende.allende_api.requests.post", return_value=response
    ) as post, patch(
        "sanatorio_allende.allende_api.requests.get", return_value=response
    ) as get:
        call_allende()

    calls = post.call_args_list + get.call_args_list
    assert calls
    assert [call.kwargs.get("timeout") for call in calls] == [15] * len(calls)
