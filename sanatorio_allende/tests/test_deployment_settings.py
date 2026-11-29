import pytest
from django.test import Client

from liftoff.deployment import allowed_hosts_from, cors_allowed_origins_from

API_HOST = "turnos-medicos.up.railway.app"
FRONTEND_ORIGIN = "https://turnos-medicos-web.up.railway.app"


class TestAllowedHosts:
    def test_serves_the_api_host_railway_healthchecks_and_local_runs(self) -> None:
        hosts = allowed_hosts_from({})

        assert API_HOST in hosts
        assert "healthcheck.railway.app" in hosts
        assert "localhost" in hosts
        assert "127.0.0.1" in hosts

    def test_a_custom_domain_can_be_added_from_the_environment(self) -> None:
        hosts = allowed_hosts_from(
            {"DJANGO_ALLOWED_HOSTS": "turnos.example.com, api.example.com"}
        )

        assert "turnos.example.com" in hosts
        assert "api.example.com" in hosts
        assert API_HOST in hosts

    def test_does_not_accept_any_host(self) -> None:
        assert "*" not in allowed_hosts_from({"DJANGO_ALLOWED_HOSTS": ""})

    @pytest.mark.django_db
    def test_a_request_for_another_host_is_rejected(self) -> None:
        """
        With any host accepted, links Django builds from the Host header (like
        password reset emails from the admin) could point to an attacker's site.
        """
        response = Client().get("/login/", HTTP_HOST="evil.example")

        assert response.status_code == 400


def preflight(origin: str, method: str = "GET") -> dict[str, str]:
    """The CORS headers a browser gets before calling the API from origin"""
    response = Client().options(
        "/api/patients/",
        HTTP_ORIGIN=origin,
        HTTP_ACCESS_CONTROL_REQUEST_METHOD=method,
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization, content-type",
    )
    return {
        name.lower(): value
        for name, value in response.headers.items()
        if name.lower().startswith("access-control-")
    }


class TestCors:
    def test_allows_the_web_app_and_the_local_vite_server(self) -> None:
        origins = cors_allowed_origins_from({})

        assert FRONTEND_ORIGIN in origins
        assert "http://localhost:5173" in origins

    def test_more_origins_can_be_added_from_the_environment(self) -> None:
        origins = cors_allowed_origins_from(
            {"CORS_ALLOWED_ORIGINS": "https://turnos.example.com"}
        )

        assert "https://turnos.example.com" in origins
        assert FRONTEND_ORIGIN in origins

    @pytest.mark.django_db
    def test_a_foreign_site_cannot_call_the_api(self) -> None:
        headers = preflight("https://evil.example")

        assert "access-control-allow-origin" not in headers

    @pytest.mark.django_db
    @pytest.mark.parametrize("method", ["GET", "POST", "PATCH", "PUT", "DELETE"])
    def test_the_web_app_can_call_the_api_with_its_bearer_token(
        self, method: str
    ) -> None:
        headers = preflight(FRONTEND_ORIGIN, method)

        assert headers["access-control-allow-origin"] == FRONTEND_ORIGIN
        assert method in headers["access-control-allow-methods"]
        assert "authorization" in headers["access-control-allow-headers"]
        assert "content-type" in headers["access-control-allow-headers"]

    @pytest.mark.django_db
    def test_browsers_do_not_send_cookies_with_api_calls(self) -> None:
        """
        The API authenticates with a Bearer token, so there is no reason to let
        a browser attach the admin's session cookie to a cross-site call.
        """
        headers = preflight(FRONTEND_ORIGIN)

        assert "access-control-allow-credentials" not in headers
