import base64
import binascii
from typing import Mapping

from cryptography.fernet import Fernet
from django.core.exceptions import ImproperlyConfigured

# Only for local runs and tests: this file is public. Spelled out so it reads
# as what it is, rather than as a leaked secret.
DEVELOPMENT_CREDENTIALS_KEY = base64.urlsafe_b64encode(
    b"development-key-never-in-product"
).decode()

ENV_VAR = "PATIENT_CREDENTIALS_KEYS"


def credentials_keys_from(environ: Mapping[str, str]) -> list[str]:
    """
    The keys in PATIENT_CREDENTIALS_KEYS, comma separated, newest first. On
    Railway a missing key stops the app from starting instead of falling back
    to the development key, which anyone can read in the repository.
    """
    keys = [key.strip() for key in environ.get(ENV_VAR, "").split(",") if key.strip()]
    if not keys:
        if environ.get("RAILWAY_ENVIRONMENT_NAME"):
            raise ImproperlyConfigured(
                f"{ENV_VAR} must be set: the patients' Allende credentials are encrypted with it"
            )
        return [DEVELOPMENT_CREDENTIALS_KEY]
    for key in keys:
        try:
            Fernet(key)
        except (ValueError, binascii.Error):
            raise ImproperlyConfigured(
                f"{ENV_VAR} has a value that is not a Fernet key "
                "(make one with Fernet.generate_key())"
            ) from None
    return keys
