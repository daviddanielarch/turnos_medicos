import json
from typing import Any
from unittest.mock import patch

import pytest
from conftest import TEST_PATIENT_PASSWORD, FakeAllende
from django.contrib.auth.models import User
from django.urls import reverse

from sanatorio_allende.models import PacienteAllende
from sanatorio_allende.services.auth import AllendeAuthService

WRONG_PASSWORD = "changed-in-the-portal"


def log_in(patient: PacienteAllende) -> None:
    """One run of the appointment search's login, which may fail"""
    try:
        AllendeAuthService(patient).login()
    except Exception:
        pass


@pytest.fixture
def sent_pushes() -> Any:
    with patch("sanatorio_allende.services.auth.send_web_push") as send:
        send.return_value = 1
        yield send


@pytest.mark.django_db
class TestRejectedPassword:
    """
    When the patient changes their password in Allende's portal, every login
    the app makes is rejected. After a few, the user is told and the app
    stops trying, so Allende doesn't lock the account.
    """

    @patch("sanatorio_allende.services.auth.time.sleep")
    def test_a_rejected_password_is_not_retried(
        self, _sleep: Any, patient: PacienteAllende, fake_allende: FakeAllende
    ) -> None:
        fake_allende.password = WRONG_PASSWORD

        log_in(patient)

        assert fake_allende.login_count == 1

    @patch("sanatorio_allende.services.auth.time.sleep")
    def test_the_fourth_rejection_notifies_the_user_once(
        self,
        _sleep: Any,
        patient: PacienteAllende,
        user: User,
        fake_allende: FakeAllende,
        sent_pushes: Any,
    ) -> None:
        fake_allende.password = WRONG_PASSWORD

        for _ in range(3):
            log_in(patient)
        assert not sent_pushes.called

        log_in(patient)

        sent_pushes.assert_called_once()
        to, message = sent_pushes.call_args.args
        assert to == user
        assert message.title == "Contraseña incorrecta"
        assert "Juan Pérez" in message.body
        assert message.url == "/patients"

    @patch("sanatorio_allende.services.auth.time.sleep")
    def test_after_the_fourth_rejection_allende_is_not_asked_again(
        self,
        _sleep: Any,
        patient: PacienteAllende,
        fake_allende: FakeAllende,
        sent_pushes: Any,
    ) -> None:
        fake_allende.password = WRONG_PASSWORD
        for _ in range(4):
            log_in(patient)

        log_in(patient)
        log_in(patient)

        assert fake_allende.login_count == 4
        sent_pushes.assert_called_once()

    @patch("sanatorio_allende.services.auth.time.sleep")
    def test_a_successful_login_forgets_earlier_rejections(
        self,
        _sleep: Any,
        patient: PacienteAllende,
        fake_allende: FakeAllende,
        sent_pushes: Any,
    ) -> None:
        fake_allende.password = WRONG_PASSWORD
        for _ in range(3):
            log_in(patient)

        fake_allende.password = TEST_PATIENT_PASSWORD
        log_in(patient)
        fake_allende.password = WRONG_PASSWORD
        log_in(patient)

        assert not sent_pushes.called

    @patch("sanatorio_allende.services.auth.time.sleep")
    def test_allende_being_down_is_not_a_wrong_password(
        self,
        _sleep: Any,
        patient: PacienteAllende,
        fake_allende: FakeAllende,
        sent_pushes: Any,
    ) -> None:
        fake_allende.down = True

        for _ in range(5):
            log_in(patient)

        assert not sent_pushes.called
        fake_allende.down = False
        log_in(patient)
        patient.refresh_from_db()
        assert patient.token is not None
        assert not patient.password_rejected

    @patch("sanatorio_allende.services.auth.time.sleep")
    def test_the_patient_list_says_the_password_was_rejected(
        self,
        _sleep: Any,
        client: Any,
        patient: PacienteAllende,
        fake_allende: FakeAllende,
        sent_pushes: Any,
    ) -> None:
        def listed() -> dict:
            response = client.get(reverse("sanatorio_allende:api_patients"))
            listed_patient: dict = json.loads(response.content)["patients"][0]
            return listed_patient

        assert listed()["password_rejected"] is False

        fake_allende.password = WRONG_PASSWORD
        for _ in range(4):
            log_in(patient)

        assert listed()["password_rejected"] is True

    @patch("sanatorio_allende.services.auth.time.sleep")
    def test_a_new_password_lets_the_search_log_in_again(
        self,
        _sleep: Any,
        client: Any,
        patient: PacienteAllende,
        fake_allende: FakeAllende,
        sent_pushes: Any,
    ) -> None:
        fake_allende.password = WRONG_PASSWORD
        for _ in range(4):
            log_in(patient)

        response = client.patch(
            reverse("sanatorio_allende:api_patients"),
            json.dumps({"patient_id": patient.id, "password": WRONG_PASSWORD}),
            content_type="application/json",
        )
        assert response.status_code == 200

        patient.refresh_from_db()
        assert not patient.password_rejected
        log_in(patient)
        patient.refresh_from_db()
        assert patient.token is not None
