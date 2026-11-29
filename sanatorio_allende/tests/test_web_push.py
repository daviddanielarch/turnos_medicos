import base64
import json
import os
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.contrib.auth.models import User
from django.test import override_settings
from pywebpush import WebPushException

from sanatorio_allende.models import PushSubscription
from sanatorio_allende.services.web_push import PushMessage, send_web_push


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def vapid_keys() -> Dict[str, str]:
    """A VAPID key pair in the format the settings expect"""
    key = ec.generate_private_key(ec.SECP256R1())
    return {
        "VAPID_PRIVATE_KEY": b64url(
            key.private_numbers().private_value.to_bytes(32, "big")
        ),
        "VAPID_PUBLIC_KEY": b64url(
            key.public_key().public_bytes(
                serialization.Encoding.X962,
                serialization.PublicFormat.UncompressedPoint,
            )
        ),
    }


def browser_subscription(user: User, endpoint: str) -> PushSubscription:
    """A subscription with real keys, as a browser would create it"""
    key = ec.generate_private_key(ec.SECP256R1())
    return PushSubscription.objects.create(
        user=user,
        endpoint=endpoint,
        p256dh=b64url(
            key.public_key().public_bytes(
                serialization.Encoding.X962,
                serialization.PublicFormat.UncompressedPoint,
            )
        ),
        auth=b64url(os.urandom(16)),
    )


MESSAGE = PushMessage(
    title="¡Nuevo turno! - BITAR IVAN JOSE - 02/12/2026 08:45",
    body="BITAR IVAN JOSE - Traumatología del HOMBRO (CONSULTA)",
    booking_url="https://backend.example/api/appointment/book/token/",
)


def push_response(status_code: int) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.ok = status_code < 400
    return response


class TestSendWebPush:
    @pytest.mark.django_db
    def test_encrypts_and_signs_for_every_device_of_the_user(
        self, user: User, evil_user: User
    ) -> None:
        """Real encryption and VAPID signing: only the HTTP call is faked"""
        phone = browser_subscription(user, "https://fcm.googleapis.com/fcm/send/phone")
        laptop = browser_subscription(
            user, "https://updates.push.services.mozilla.com/wpush/v2/laptop"
        )
        browser_subscription(
            evil_user, "https://fcm.googleapis.com/fcm/send/someone-else"
        )

        with override_settings(**vapid_keys()), patch(
            "pywebpush.requests.post", return_value=push_response(201)
        ) as mock_post:
            sent = send_web_push(user, MESSAGE)

        assert sent == 2
        endpoints = {call[0][0] for call in mock_post.call_args_list}
        assert endpoints == {phone.endpoint, laptop.endpoint}
        headers = mock_post.call_args[1]["headers"]
        assert headers["authorization"].startswith("vapid t=")
        assert headers["content-encoding"] == "aes128gcm"

    @pytest.mark.django_db
    @patch("sanatorio_allende.services.web_push.webpush")
    def test_payload_carries_the_reservar_link_for_the_service_worker(
        self, mock_webpush: Any, user: User
    ) -> None:
        browser_subscription(user, "https://fcm.googleapis.com/fcm/send/phone")

        with override_settings(**vapid_keys()):
            send_web_push(user, MESSAGE)

        payload = json.loads(mock_webpush.call_args[1]["data"])
        assert payload == {
            "title": MESSAGE.title,
            "body": MESSAGE.body,
            "url": "/",
            "booking_url": MESSAGE.booking_url,
        }

    @pytest.mark.django_db
    def test_stored_endpoints_that_are_not_a_push_service_are_never_called(
        self, user: User
    ) -> None:
        """Rows saved before the endpoint was checked cannot reach the network"""
        phone = browser_subscription(user, "https://fcm.googleapis.com/fcm/send/phone")
        browser_subscription(user, "http://backend.railway.internal:8080/admin/")

        with override_settings(**vapid_keys()), patch(
            "pywebpush.requests.post", return_value=push_response(201)
        ) as mock_post:
            sent = send_web_push(user, MESSAGE)

        assert sent == 1
        assert [call[0][0] for call in mock_post.call_args_list] == [phone.endpoint]
        # It can never deliver, so it is not kept around
        assert list(PushSubscription.objects.all()) == [phone]

    @pytest.mark.django_db
    @pytest.mark.parametrize("status_code", [404, 410])
    @patch("sanatorio_allende.services.web_push.webpush")
    def test_subscriptions_the_browser_dropped_are_deleted(
        self, mock_webpush: Any, user: User, status_code: int
    ) -> None:
        browser_subscription(user, "https://web.push.apple.com/gone")
        mock_webpush.side_effect = WebPushException(
            "gone", response=push_response(status_code)
        )

        with override_settings(**vapid_keys()):
            sent = send_web_push(user, MESSAGE)

        assert sent == 0
        assert not PushSubscription.objects.exists()

    @pytest.mark.django_db
    @patch("sanatorio_allende.services.web_push.webpush")
    def test_other_failures_keep_the_subscription_and_do_not_raise(
        self, mock_webpush: Any, user: User
    ) -> None:
        browser_subscription(user, "https://fcm.googleapis.com/fcm/send/phone")
        mock_webpush.side_effect = WebPushException("busy", response=push_response(503))

        with override_settings(**vapid_keys()):
            assert send_web_push(user, MESSAGE) == 0

        assert PushSubscription.objects.count() == 1

    @pytest.mark.django_db
    @patch("sanatorio_allende.services.web_push.webpush")
    def test_nothing_is_sent_without_vapid_keys(
        self, mock_webpush: Any, user: User
    ) -> None:
        browser_subscription(user, "https://fcm.googleapis.com/fcm/send/phone")

        with override_settings(VAPID_PRIVATE_KEY="", VAPID_PUBLIC_KEY=""):
            assert send_web_push(user, MESSAGE) == 0

        mock_webpush.assert_not_called()
