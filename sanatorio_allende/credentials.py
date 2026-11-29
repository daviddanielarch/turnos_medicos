"""
Encryption of the patients' Allende credentials (DNI, password, session token).

They have to be readable, since the app logs in to Allende with them, so they
are encrypted (Fernet: AES-128-CBC + HMAC-SHA256) rather than hashed. The keys
come from PATIENT_CREDENTIALS_KEYS (liftoff/credentials_keys.py), newest first:
new values are encrypted with the first one and any of them can decrypt, which
is how a key is rotated.

A DNI also has to be looked up, which an encrypted value can't be, so each
patient keeps an HMAC of their DNI next to it: the same DNI always gives the
same HMAC, and the HMAC doesn't give the DNI back.
"""

import hashlib
import hmac

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings


def _fernet() -> MultiFernet:
    return MultiFernet([Fernet(key) for key in settings.PATIENT_CREDENTIALS_KEYS])


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    return _fernet().decrypt(value.encode()).decode()


def is_encrypted(value: str) -> bool:
    try:
        decrypt(value)
    except InvalidToken:
        return False
    return True


def _index_key(key: str) -> bytes:
    # A key of its own for the HMAC, so the encryption key isn't used twice
    return HKDF(
        algorithm=hashes.SHA256(), length=32, salt=None, info=b"patient-dni-index"
    ).derive(key.encode())


def _dni_index_with(key: str, dni: str) -> str:
    return hmac.new(_index_key(key), dni.strip().encode(), hashlib.sha256).hexdigest()


def dni_index(dni: str) -> str:
    """The HMAC stored next to a DNI, made with the newest key"""
    return _dni_index_with(settings.PATIENT_CREDENTIALS_KEYS[0], dni)


def dni_indexes(dni: str) -> list[str]:
    """The HMAC of a DNI under every key, so rows not yet rotated are found too"""
    return [_dni_index_with(key, dni) for key in settings.PATIENT_CREDENTIALS_KEYS]
