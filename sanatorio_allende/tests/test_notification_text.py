import datetime
from zoneinfo import ZoneInfo

import pytest

from sanatorio_allende.services.notification_text import appointment_when, prettify

CORDOBA = ZoneInfo("America/Argentina/Cordoba")
UTC = datetime.timezone.utc

# Sunday 30 November 2025, mid-morning in Córdoba
NOW = datetime.datetime(2025, 11, 30, 9, 0, tzinfo=CORDOBA)


def at(
    day: int, hour: int, minute: int = 0, month: int = 12, year: int = 2025
) -> datetime.datetime:
    return datetime.datetime(year, month, day, hour, minute, tzinfo=CORDOBA)


class TestAppointmentWhen:
    @pytest.mark.parametrize(
        "appointment, expected",
        [
            (at(3, 8), "miércoles 3/12, 08:00"),
            (at(4, 10, 30), "jueves 4/12, 10:30"),
            (at(5, 17, 45), "viernes 5/12, 17:45"),
            (at(6, 9), "sábado 6/12, 09:00"),
            (at(7, 9), "domingo 7/12, 09:00"),
            (at(8, 9), "lunes 8/12, 09:00"),
            (at(9, 9), "martes 9/12, 09:00"),
        ],
    )
    def test_names_the_weekday_in_spanish(
        self, appointment: datetime.datetime, expected: str
    ) -> None:
        assert appointment_when(appointment, NOW) == expected

    def test_today(self) -> None:
        assert appointment_when(at(30, 18, 15, month=11), NOW) == "hoy, 18:15"

    def test_tomorrow(self) -> None:
        assert appointment_when(at(1, 7, 30), NOW) == "mañana, 07:30"

    def test_tomorrow_starts_at_midnight_in_cordoba_not_utc(self) -> None:
        # 23:30 on Sunday in Córdoba is already Monday 02:30 in UTC
        late_tonight = datetime.datetime(2025, 12, 1, 2, 30, tzinfo=UTC)
        now = datetime.datetime(2025, 11, 30, 23, 0, tzinfo=CORDOBA)

        assert appointment_when(late_tonight, now) == "hoy, 23:30"

    def test_shows_a_utc_time_in_cordoba_time(self) -> None:
        # How Postgres hands back a stored appointment: aware, in UTC
        stored = datetime.datetime(2025, 12, 4, 13, 30, tzinfo=UTC)

        assert appointment_when(stored, NOW) == "jueves 4/12, 10:30"

    def test_shows_the_year_only_when_it_is_not_this_one(self) -> None:
        next_year = at(6, 11, month=1, year=2026)

        assert appointment_when(next_year, NOW) == "martes 6/1/2026, 11:00"


class TestPrettify:
    @pytest.mark.parametrize(
        "allende, shown",
        [
            ("DRA. PEREYRA", "Dra. Pereyra"),
            ("DERMATOLOGÍA", "Dermatología"),
            ("CIRUGIA DE CABEZA Y CUELLO", "Cirugia de Cabeza y Cuello"),
            ("DE LA FUENTE, MARÍA", "De la Fuente, María"),
        ],
    )
    def test_turns_allende_capitals_into_title_case(
        self, allende: str, shown: str
    ) -> None:
        assert prettify(allende) == shown

    def test_leaves_names_already_in_mixed_case(self) -> None:
        assert prettify("Primera vez") == "Primera vez"
