import re
from typing import Any, Mapping

from sentry_sdk.scrubber import DEFAULT_DENYLIST, EventScrubber

FILTERED = "[Filtered]"

# Variable names that hold tokens, passwords or patients' document numbers
# here, on top of the SDK's own list (which already has token and password)
SECRET_VARIABLE_NAMES = [
    "access_token",
    "auth_header",
    "management_token",
    "booking_token",
    "vapid_private_key",
    "docid",
]

# The push notification's Reservar link: its token is enough to book
BOOKING_TOKEN_IN_PATH = re.compile(r"(/api/appointment/book/)[^/?#]+")

SECRET_HEADERS = {"authorization", "cookie"}


def sentry_options_from(environ: Mapping[str, str]) -> dict[str, Any]:
    """
    How the app reports to Sentry: no personal data or request bodies, secrets
    scrubbed, and a sample of traces and profiles (SENTRY_TRACES_SAMPLE_RATE
    and SENTRY_PROFILE_SESSION_SAMPLE_RATE, a tenth by default).
    """
    return {
        "send_default_pii": False,
        "max_request_body_size": "never",
        "event_scrubber": EventScrubber(
            denylist=[*DEFAULT_DENYLIST, *SECRET_VARIABLE_NAMES], recursive=True
        ),
        "before_send": scrub_event,
        "before_send_transaction": scrub_event,
        "traces_sample_rate": float(environ.get("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        "profile_session_sample_rate": float(
            environ.get("SENTRY_PROFILE_SESSION_SAMPLE_RATE", "0.1")
        ),
        "profile_lifecycle": "trace",
    }


def scrub_event(event: dict[str, Any], hint: Any) -> dict[str, Any]:
    """
    Removes from an event's request what could let someone act as a user:
    the body (patients' passwords and document numbers), the Authorization
    header and cookies, and the booking token in the URL.
    """
    request = event.get("request")
    if not request:
        return event
    request.pop("data", None)
    request.pop("cookies", None)
    request["headers"] = {
        name: value
        for name, value in request.get("headers", {}).items()
        if name.lower() not in SECRET_HEADERS
    }
    if "url" in request:
        request["url"] = BOOKING_TOKEN_IN_PATH.sub(rf"\1{FILTERED}", request["url"])
    return event
