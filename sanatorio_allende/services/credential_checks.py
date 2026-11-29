"""
How often a user may have Allende check patient credentials. Each check is a
login at Allende, so unlimited checks would let the app be used to guess
Allende passwords, and Allende could then block the server for everyone.

The count lives in Django's cache. The default LocMemCache is per process:
exact with one gunicorn worker, and the limit times the workers with more.
"""

from django.core.cache import cache

CHECKS_PER_WINDOW = 5
WINDOW_SECONDS = 60 * 60


def take_credential_check(user_id: int) -> bool:
    """
    Count one credential check for the user. False when the user already used
    the window's checks; the window starts at their first check.
    """
    key = f"allende-credential-checks:{user_id}"
    if cache.add(key, 1, timeout=WINDOW_SECONDS):
        return True
    try:
        return cache.incr(key) <= CHECKS_PER_WINDOW
    except ValueError:
        # The window ended between add and incr
        return take_credential_check(user_id)
