import json
import logging
from dataclasses import asdict, dataclass
from typing import Optional
from urllib.parse import urlsplit

import requests
from django.conf import settings
from django.contrib.auth.models import User
from py_vapid import Vapid
from pywebpush import WebPushException, webpush

from sanatorio_allende.models import PushSubscription

logger = logging.getLogger(__name__)

# Push services drop a notification not delivered by then; an appointment
# alert older than this is stale anyway
TIME_TO_LIVE_SECONDS = 6 * 60 * 60
REQUEST_TIMEOUT_SECONDS = 10
# The push service answers these once the browser dropped the subscription
SUBSCRIPTION_GONE = {404, 410}

# Where browsers' push services take notifications: Chrome and most Chromium
# browsers use FCM, Firefox Mozilla's autopush, Edge Windows' WNS and Safari
# Apple's. Any other endpoint would make the server call a URL a user chose,
# e.g. into the private network. Kept in step with
# github.com/pushpad/known-push-services, minus retired and staging hosts.
PUSH_SERVICE_HOSTS = {"fcm.googleapis.com"}
PUSH_SERVICE_DOMAINS = (
    ".push.services.mozilla.com",
    ".notify.windows.com",
    ".push.apple.com",
)


@dataclass(frozen=True)
class PushMessage:
    title: str
    body: str
    # Opened when the notification itself is tapped
    url: str = "/"
    # Called by the service worker's Reservar button, when there is one
    booking_url: Optional[str] = None


def is_push_service(endpoint: str) -> bool:
    """Whether the endpoint is a browser push service's, over https"""
    try:
        url = urlsplit(endpoint)
        port = url.port
    except ValueError:
        return False
    host = url.hostname or ""
    return (
        url.scheme == "https"
        and port in (None, 443)
        and (host in PUSH_SERVICE_HOSTS or host.endswith(PUSH_SERVICE_DOMAINS))
    )


def send_web_push(user: User, message: PushMessage) -> int:
    """
    Send the message to every browser where the user turned on notifications.
    Returns how many got it. Failures are logged, never raised, so they cannot
    stop the appointment search.
    """
    if not (settings.VAPID_PRIVATE_KEY and settings.VAPID_PUBLIC_KEY):
        return 0

    vapid = Vapid.from_raw(settings.VAPID_PRIVATE_KEY.encode())
    data = json.dumps(asdict(message))
    sent = 0
    for subscription in PushSubscription.objects.filter(user=user):
        # Saved before endpoints were checked: it can never deliver
        if not is_push_service(subscription.endpoint):
            subscription.delete()
            continue
        try:
            webpush(
                subscription_info={
                    "endpoint": subscription.endpoint,
                    "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth},
                },
                data=data,
                vapid_private_key=vapid,
                # webpush adds aud and exp to the claims, so each call needs its own
                vapid_claims={"sub": settings.VAPID_SUBJECT},
                ttl=TIME_TO_LIVE_SECONDS,
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers={"Urgency": "high"},
            )
            sent += 1
        except WebPushException as e:
            status = getattr(e.response, "status_code", None)
            if status in SUBSCRIPTION_GONE:
                subscription.delete()
            else:
                logger.warning("web push to %s failed: %s", subscription.id, e)
        except requests.RequestException as e:
            logger.warning("web push to %s failed: %s", subscription.id, e)
    return sent
