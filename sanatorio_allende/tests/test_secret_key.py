import pytest
from django.core.exceptions import ImproperlyConfigured

from liftoff.secret_key import DEVELOPMENT_SECRET_KEY, secret_key_from


class TestSecretKey:
    def test_uses_the_key_from_the_environment(self) -> None:
        environ = {
            "DJANGO_SECRET_KEY": "a-real-secret",
            "RAILWAY_ENVIRONMENT_NAME": "production",
        }

        assert secret_key_from(environ) == "a-real-secret"

    def test_refuses_to_start_on_railway_without_a_key(self) -> None:
        """
        Falling back to a key that is in the repository would let anyone forge
        sessions in production, so a missing key must stop the deploy instead.
        """
        with pytest.raises(ImproperlyConfigured, match="DJANGO_SECRET_KEY"):
            secret_key_from({"RAILWAY_ENVIRONMENT_NAME": "production"})

    def test_empty_key_counts_as_missing(self) -> None:
        with pytest.raises(ImproperlyConfigured):
            secret_key_from(
                {"DJANGO_SECRET_KEY": "  ", "RAILWAY_ENVIRONMENT_NAME": "production"}
            )

    def test_local_runs_get_a_development_key(self) -> None:
        assert secret_key_from({}) == DEVELOPMENT_SECRET_KEY
