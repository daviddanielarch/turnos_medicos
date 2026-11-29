import logging
from dataclasses import dataclass
from typing import List, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

NTFY_SERVER = "https://ntfy.sh"
# ntfy's "high" priority: a long vibration and a pop-over on phones
HIGH_PRIORITY = 4
REQUEST_TIMEOUT_SECONDS = 10


@dataclass(frozen=True)
class NtfyResult:
    success: bool
    error: Optional[str] = None


def reservar_button(booking_token: str) -> dict:
    """
    An ntfy action button that books the announced appointment. The ntfy app
    calls the link itself, so the token in it is the only credential.
    """
    return {
        "action": "http",
        "label": "Reservar",
        "url": f"{settings.BACKEND_PUBLIC_URL}/api/appointment/book/{booking_token}/",
        "method": "POST",
        # Dismiss the notification once tapped; the result comes as a new one
        "clear": True,
    }


def send_ntfy(
    topic: str, title: str, message: str, actions: Optional[List[dict]] = None
) -> NtfyResult:
    """
    Publish to an ntfy.sh topic. A failure is reported in the result rather
    than raised, so it never stops the appointment search.
    """
    # Publishing JSON at the server root, instead of the Title header, keeps
    # non-ASCII text such as "¡Nuevo turno!" intact
    try:
        response = requests.post(
            NTFY_SERVER,
            json={
                "topic": topic,
                "title": title,
                "message": message,
                "priority": HIGH_PRIORITY,
                **({"actions": actions} if actions else {}),
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as e:
        logger.warning("ntfy publish to %s failed: %s", topic, e)
        return NtfyResult(success=False, error=str(e))

    if not response.ok:
        error = f"HTTP {response.status_code}: {response.text[:200]}"
        logger.warning("ntfy publish to %s failed: %s", topic, error)
        return NtfyResult(success=False, error=error)
    return NtfyResult(success=True)
