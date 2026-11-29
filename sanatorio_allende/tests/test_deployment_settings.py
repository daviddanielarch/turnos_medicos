import importlib
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterator

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth.models import User
from django.test import Client
from django.urls import clear_url_caches

import liftoff.urls
from liftoff.deployment import (
    admin_enabled_from,
    allowed_hosts_from,
    cors_allowed_origins_from,
    hsts_seconds_from,
    is_production,
)

API_HOST = "api.secancelo.com.ar"
FRONTEND_ORIGIN = "https://secancelo.com.ar"
# Where production lived before secancelo.com.ar
RAILWAY_API_HOST = "turnos-medicos.up.railway.app"
RAILWAY_FRONTEND_ORIGIN = "https://turnos-medicos-web.up.railway.app"


class TestAllowedHosts:
    def test_serves_the_api_host_railway_healthchecks_and_local_runs(self) -> None:
        hosts = allowed_hosts_from({})

        assert API_HOST in hosts
        assert "healthcheck.railway.app" in hosts
        assert "localhost" in hosts
        assert "127.0.0.1" in hosts

    def test_still_serves_the_railway_host(self) -> None:
        """Apps installed before the move and links already sent still use it"""
        assert RAILWAY_API_HOST in allowed_hosts_from({})

    def test_a_custom_domain_can_be_added_from_the_environment(self) -> None:
        hosts = allowed_hosts_from(
            {"DJANGO_ALLOWED_HOSTS": "turnos.example.com, api.example.com"}
        )

        assert {"turnos.example.com", "api.example.com", API_HOST} <= set(hosts)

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

    @pytest.mark.django_db
    def test_the_web_app_on_its_railway_domain_can_still_call_the_api(self) -> None:
        """Apps installed before the move still run on the Railway domain"""
        headers = preflight(RAILWAY_FRONTEND_ORIGIN)

        assert headers["access-control-allow-origin"] == RAILWAY_FRONTEND_ORIGIN

    def test_more_origins_can_be_added_from_the_environment(self) -> None:
        origins = cors_allowed_origins_from(
            {"CORS_ALLOWED_ORIGINS": "https://turnos.example.com"}
        )

        assert {"https://turnos.example.com", FRONTEND_ORIGIN} <= set(origins)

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


class TestHttps:
    def test_production_is_where_railway_runs_the_app(self) -> None:
        assert is_production({"RAILWAY_ENVIRONMENT_NAME": "production"})
        assert not is_production({})

    def test_production_asks_browsers_to_use_https_for_a_day(self) -> None:
        """
        A short max-age first: if HTTPS breaks, browsers forget it in a day
        """
        assert hsts_seconds_from({"RAILWAY_ENVIRONMENT_NAME": "production"}) == 86400

    def test_the_hsts_max_age_can_be_raised_from_the_environment(self) -> None:
        environ = {
            "RAILWAY_ENVIRONMENT_NAME": "production",
            "DJANGO_HSTS_SECONDS": "31536000",
        }

        assert hsts_seconds_from(environ) == 31536000

    def test_local_runs_over_http_get_no_hsts(self) -> None:
        assert hsts_seconds_from({"DJANGO_HSTS_SECONDS": "31536000"}) == 0

    def test_production_passes_djangos_deployment_checklist(self) -> None:
        """
        Runs `manage.py check --deploy` as Railway would start the app. The only
        warnings left are on purpose: no SSL redirect (security.W008), since
        Railway's healthcheck reaches the app over plain HTTP, and no HSTS
        preload (security.W021), which is hard to undo.
        """
        project_root = Path(__file__).resolve().parents[2]
        environ = {
            **os.environ,
            "RAILWAY_ENVIRONMENT_NAME": "production",
            "DJANGO_SECRET_KEY": "x" * 20 + "a-long-and-varied-secret-key-0123456789",
            "PATIENT_CREDENTIALS_KEYS": Fernet.generate_key().decode(),
        }

        result = subprocess.run(
            [sys.executable, "manage.py", "check", "--deploy"],
            cwd=project_root,
            env=environ,
            capture_output=True,
            text=True,
        )

        warnings = {
            word.strip(":)")
            for word in (result.stdout + result.stderr).split()
            if word.startswith("(security.")
        }
        assert warnings == {"(security.W008", "(security.W021"}, result.stderr

    @pytest.mark.django_db
    def test_the_admin_login_works_behind_railways_https_proxy(self) -> None:
        """
        Railway's proxy talks to the app over HTTP and says the visitor used
        HTTPS in X-Forwarded-Proto. Unless Django trusts that header (or lists
        the site in CSRF_TRUSTED_ORIGINS), the admin's CSRF check compares the
        browser's https:// Origin to http:// and refuses the login.
        """
        User.objects.create_superuser("owner", password="a-test-password")
        client = Client(enforce_csrf_checks=True)
        through_proxy = {"Host": API_HOST, "X-Forwarded-Proto": "https"}
        client.get("/admin/login/", headers=through_proxy)

        response = client.post(
            "/admin/login/",
            {
                "username": "owner",
                "password": "a-test-password",
                "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            },
            headers={**through_proxy, "Origin": f"https://{API_HOST}"},
        )

        assert response.status_code == 302

    @pytest.mark.django_db
    def test_responses_forbid_framing_and_content_sniffing(self) -> None:
        response = Client().get("/login/")

        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Referrer-Policy"] == "same-origin"


@pytest.fixture
def admin_disabled(settings: Any) -> Iterator[None]:
    """The URLs as production loads them without DJANGO_ADMIN_ENABLED"""
    enabled = settings.ADMIN_ENABLED
    settings.ADMIN_ENABLED = False
    importlib.reload(liftoff.urls)
    clear_url_caches()
    yield
    settings.ADMIN_ENABLED = enabled
    importlib.reload(liftoff.urls)
    clear_url_caches()


class TestAdmin:
    def test_production_has_no_admin_unless_the_owner_turns_it_on(self) -> None:
        production = {"RAILWAY_ENVIRONMENT_NAME": "production"}

        assert not admin_enabled_from(production)
        assert admin_enabled_from({**production, "DJANGO_ADMIN_ENABLED": "true"})
        assert not admin_enabled_from({**production, "DJANGO_ADMIN_ENABLED": "no"})

    def test_local_runs_have_the_admin(self) -> None:
        assert admin_enabled_from({})
        assert not admin_enabled_from({"DJANGO_ADMIN_ENABLED": "false"})

    @pytest.mark.django_db
    def test_a_disabled_admin_is_not_found(self, admin_disabled: None) -> None:
        """
        The admin has no rate limit or second factor, so in production its
        login page is not even there unless the owner needs it.
        """
        assert Client().get("/admin/login/").status_code == 404

    @pytest.mark.django_db
    def test_an_enabled_admin_is_served(self) -> None:
        assert Client().get("/admin/login/").status_code == 200
