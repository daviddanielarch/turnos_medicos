"""How appointments read in a push notification"""

import datetime
import re

from django.utils import timezone

# Indexed by datetime.weekday(), Monday first; spelled out here so the text
# does not depend on the server's locale
WEEKDAYS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def appointment_when(appointment: datetime.datetime, now: datetime.datetime) -> str:
    """
    The appointment's day and time in Argentina, e.g. "jueves 4/12, 10:30",
    "hoy, 18:15" or "mañana, 07:30"; the year only when it is not this one
    """
    local = timezone.localtime(appointment)
    today = timezone.localtime(now).date()

    days_away = (local.date() - today).days
    if days_away == 0:
        day = "hoy"
    elif days_away == 1:
        day = "mañana"
    else:
        day = f"{WEEKDAYS[local.weekday()]} {local.day}/{local.month}"
        if local.year != today.year:
            day += f"/{local.year}"

    return f"{day}, {local:%H:%M}"


# Same rule as prettify() in frontend/src/format.ts, so a doctor reads the
# same in the app and in its notifications
CONNECTORS = {"a", "con", "de", "del", "e", "el", "en", "la", "las", "los", "y"}
WORD = re.compile(r"[^\W\d_]+")


def prettify(text: str) -> str:
    """Allende sends names in capitals; show them in title case instead"""
    if text != text.upper():
        return text

    words = 0

    def title_case(match: re.Match[str]) -> str:
        nonlocal words
        word = match.group()
        words += 1
        return word if words > 1 and word in CONNECTORS else word.capitalize()

    return WORD.sub(title_case, text.lower())
