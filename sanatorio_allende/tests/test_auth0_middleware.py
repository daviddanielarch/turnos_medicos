"""
The Auth0 middleware in front of the API, exercised through real HTTP requests.

Tokens are real RS256 JWTs signed with a key generated here; a fake Auth0
serves that key's JWKS and the Management API, so nothing reaches the network.
"""

import logging
import time
from typing import Any, Dict, Iterator, List, Optional
from unittest.mock import MagicMock, patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.test import Client
from django.urls import reverse

AUTH0_MIDDLEWARE = "sanatorio_allende.auth0_middleware.Auth0Middleware"
SPA_CLIENT_ID = "8IYHXBrV3fqEEfFsupCZNfXc8ikTS8CB"
AUTH0_USER_ID = "auth0|alice"
KEY_ID = "test-key"


def new_private_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


AUTH0_SIGNING_KEY = new_private_key()


class FakeAuth0:
    """Stands in for the Auth0 tenant: its JWKS endpoint and its Management API"""

    def __init__(self) -> None:
        public_jwk = jwt.algorithms.RSAAlgorithm.to_jwk(
            AUTH0_SIGNING_KEY.public_key(), as_dict=True
        )
        self.jwks = {"keys": [{**public_jwk, "kid": KEY_ID, "use": "sig"}]}
        self.jwks_fetches = 0
        self.http_calls: List[Dict[str, Any]] = []

    def fetch_jwks(self, jwks_client: jwt.PyJWKClient) -> Dict[str, Any]:
        self.jwks_fetches += 1
        self.http_calls.append({"url": jwks_client.uri, "timeout": jwks_client.timeout})
        return self.jwks

    @staticmethod
    def _response(payload: Dict[str, Any]) -> MagicMock:
        response = MagicMock()
        response.json.return_value = payload
        return response

    def post(self, url: str, **kwargs: Any) -> MagicMock:
        self.http_calls.append({"url": url, **kwargs})
        if url.endswith("/oauth/token"):
            return self._response({"access_token": "management-token"})
        raise AssertionError(f"Unexpected POST to {url}")

    def get(self, url: str, **kwargs: Any) -> MagicMock:
        self.http_calls.append({"url": url, **kwargs})
        if "/api/v2/users/" in url:
            return self._response({"email": "alice@example.com", "name": "Alice Doe"})
        raise AssertionError(f"Unexpected GET to {url}")


@pytest.fixture
def fake_auth0() -> Iterator[FakeAuth0]:
    fake = FakeAuth0()
    with patch.object(
        jwt.PyJWKClient, "fetch_data", autospec=True, side_effect=fake.fetch_jwks
    ), patch(
        "sanatorio_allende.auth0_middleware.requests.post", side_effect=fake.post
    ), patch(
        "sanatorio_allende.auth0_middleware.requests.get", side_effect=fake.get
    ):
        yield fake


@pytest.fixture
def api(settings: Any, fake_auth0: FakeAuth0) -> Client:
    """A client of the API with the Auth0 middleware in place, as in production"""
    settings.MIDDLEWARE = [*settings.MIDDLEWARE, AUTH0_MIDDLEWARE]
    settings.AUTH0_MANAGEMENT_CLIENT_ID = "management-client"
    settings.AUTH0_MANAGEMENT_CLIENT_SECRET = "management-secret"
    return Client()


@pytest.fixture
def alice() -> User:
    return User.objects.create_user(username=AUTH0_USER_ID)


def make_token(
    settings: Any,
    key: Optional[rsa.RSAPrivateKey] = None,
    **claims: Any,
) -> str:
    """An access token like the one Auth0 issues to the SPA, with `claims` overriding it"""
    now = int(time.time())
    payload = {
        "iss": settings.AUTH0_ISSUER,
        "aud": [settings.AUTH0_AUDIENCE, f"https://{settings.AUTH0_DOMAIN}/userinfo"],
        "sub": AUTH0_USER_ID,
        "azp": SPA_CLIENT_ID,
        "iat": now,
        "exp": now + 3600,
        **claims,
    }
    payload = {name: value for name, value in payload.items() if value is not None}
    return jwt.encode(
        payload,
        key or AUTH0_SIGNING_KEY,
        algorithm="RS256",
        headers={"kid": KEY_ID},
    )


def list_patients(api: Client, token: str) -> Any:
    return api.get(
        reverse("sanatorio_allende:api_patients"),
        HTTP_AUTHORIZATION=f"Bearer {token}",
    )


@pytest.mark.django_db
class TestTokenValidation:
    def test_a_valid_token_from_the_app_lets_the_user_in(
        self, api: Client, settings: Any, alice: User
    ) -> None:
        response = list_patients(api, make_token(settings))

        assert response.status_code == 200
        assert response.json()["patients"] == []

    @pytest.mark.parametrize(
        "claims",
        [
            pytest.param({"exp": int(time.time()) - 60}, id="expired"),
            pytest.param({"exp": None}, id="without-expiry"),
            pytest.param({"aud": "https://another-api.example.com/"}, id="audience"),
            pytest.param({"iss": "https://evil.auth0.com/"}, id="issuer"),
        ],
    )
    def test_rejects_a_token_with_a_wrong_claim(
        self, api: Client, settings: Any, alice: User, claims: Dict[str, Any]
    ) -> None:
        response = list_patients(api, make_token(settings, **claims))

        assert response.status_code == 401

    def test_rejects_a_token_signed_by_another_key(
        self, api: Client, settings: Any, alice: User
    ) -> None:
        token = make_token(settings, key=new_private_key())

        assert list_patients(api, token).status_code == 401

    def test_rejects_a_token_that_is_not_a_jwt_without_calling_auth0(
        self, api: Client, fake_auth0: FakeAuth0
    ) -> None:
        assert list_patients(api, "x").status_code == 401
        assert fake_auth0.jwks_fetches == 0


@pytest.mark.django_db
class TestRejectionLogging:
    """Anyone can send a bad token, so a rejection must not page anyone"""

    def test_a_rejected_token_is_logged_below_error_level(
        self, api: Client, settings: Any, alice: User, caplog: Any
    ) -> None:
        token = make_token(settings, azp="another-client-of-the-tenant")

        with caplog.at_level(logging.INFO):
            assert list_patients(api, token).status_code == 401
            assert list_patients(api, "x").status_code == 401

        assert caplog.records
        assert all(record.levelno < logging.ERROR for record in caplog.records)


@pytest.mark.django_db
class TestStatelessRequests:
    def test_an_authenticated_request_does_not_open_a_session(
        self, api: Client, settings: Any, alice: User
    ) -> None:
        response = list_patients(api, make_token(settings))

        assert response.status_code == 200
        assert "sessionid" not in response.cookies
        assert Session.objects.count() == 0


@pytest.mark.django_db
class TestClientAllowlist:
    """Only tokens issued to our own app are accepted, not any client of the tenant"""

    def test_rejects_a_token_issued_to_another_client(
        self, api: Client, settings: Any, alice: User
    ) -> None:
        token = make_token(settings, azp="another-client-of-the-tenant")

        assert list_patients(api, token).status_code == 401

    def test_rejects_a_token_that_does_not_say_which_client_it_was_issued_to(
        self, api: Client, settings: Any, alice: User
    ) -> None:
        assert list_patients(api, make_token(settings, azp=None)).status_code == 401

    def test_accepts_every_client_in_the_allowlist(
        self, api: Client, settings: Any, alice: User
    ) -> None:
        settings.AUTH0_ALLOWED_CLIENT_IDS = [SPA_CLIENT_ID, "mobile-app"]

        assert (
            list_patients(api, make_token(settings, azp="mobile-app")).status_code
            == 200
        )


@pytest.mark.django_db
class TestJwksCache:
    def test_fetches_the_signing_keys_once_for_several_requests(
        self, api: Client, settings: Any, alice: User, fake_auth0: FakeAuth0
    ) -> None:
        for _ in range(3):
            assert list_patients(api, make_token(settings)).status_code == 200

        assert fake_auth0.jwks_fetches == 1

    def test_fetches_the_signing_keys_with_a_timeout(
        self, api: Client, settings: Any, alice: User, fake_auth0: FakeAuth0
    ) -> None:
        list_patients(api, make_token(settings))

        assert fake_auth0.http_calls == [
            {
                "url": f"https://{settings.AUTH0_DOMAIN}/.well-known/jwks.json",
                "timeout": 10,
            }
        ]


@pytest.mark.django_db
class TestFirstVisit:
    """A user's first request creates their account from the Auth0 Management API"""

    @pytest.fixture
    def dedicated_api(self, settings: Any) -> None:
        settings.AUTH0_AUDIENCE = "https://turnos-medicos-api"

    def test_creates_the_user_from_their_auth0_profile(
        self, api: Client, settings: Any, dedicated_api: None
    ) -> None:
        assert list_patients(api, make_token(settings)).status_code == 200

        user = User.objects.get(username=AUTH0_USER_ID)
        assert (user.email, user.first_name, user.last_name) == (
            "alice@example.com",
            "Alice",
            "Doe",
        )

    def test_asks_for_a_management_api_token_whatever_the_app_audience(
        self, api: Client, settings: Any, fake_auth0: FakeAuth0, dedicated_api: None
    ) -> None:
        list_patients(api, make_token(settings))

        token_request = next(
            call for call in fake_auth0.http_calls if call["url"].endswith("/token")
        )
        assert token_request["json"]["audience"] == (
            f"https://{settings.AUTH0_DOMAIN}/api/v2/"
        )

    def test_every_call_to_auth0_has_a_timeout(
        self, api: Client, settings: Any, fake_auth0: FakeAuth0
    ) -> None:
        list_patients(api, make_token(settings))

        assert len(fake_auth0.http_calls) == 3
        assert [call.get("timeout") for call in fake_auth0.http_calls] == [10, 10, 10]
