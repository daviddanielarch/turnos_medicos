from typing import Mapping

from django.core.exceptions import ImproperlyConfigured

from liftoff.deployment import is_production

# Only for local runs and tests. Anything signed with it can be forged, since
# this file is public.
DEVELOPMENT_SECRET_KEY = "insecure-local-development-key-never-used-in-production"


def secret_key_from(environ: Mapping[str, str]) -> str:
    """
    Django's SECRET_KEY, from DJANGO_SECRET_KEY. On Railway, which always sets
    RAILWAY_ENVIRONMENT_NAME, a missing key stops the app from starting rather
    than falling back to a key anyone can read in the repository.
    """
    key = environ.get("DJANGO_SECRET_KEY", "").strip()
    if key:
        return key
    if is_production(environ):
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY must be set: without it anyone could forge sessions"
        )
    return DEVELOPMENT_SECRET_KEY
