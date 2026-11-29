import pytest
from django.test import Client

from liftoff.deployment import allowed_hosts_from

API_HOST = "turnos-medicos.up.railway.app"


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
