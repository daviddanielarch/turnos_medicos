"""How appointments read in a push notification"""

import datetime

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
