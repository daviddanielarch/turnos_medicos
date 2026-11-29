from typing import Any

from liftoff.sentry import scrub_event, sentry_options_from

BOOKING_TOKEN = "s3cr3t-booking-token"


def request_event() -> dict[str, Any]:
    """An error event as Sentry's Django integration reports it"""
    return {
        "transaction": "/api/appointment/book/{token}/",
        "request": {
            "url": f"https://turnos-medicos.up.railway.app/api/appointment/book/{BOOKING_TOKEN}/",
            "method": "POST",
            "headers": {
                "Authorization": "Bearer eyJ.a-real-access-token",
                "Cookie": "sessionid=abc",
                "Content-Type": "application/json",
            },
            "cookies": {"sessionid": "abc"},
            "data": {"docid": "30123456", "password": "the-patients-password"},
        },
    }


class TestScrubEvent:
    def test_drops_the_request_body(self) -> None:
        event = scrub_event(request_event(), {})

        assert "data" not in event["request"]

    def test_drops_the_access_token_and_cookies(self) -> None:
        event = scrub_event(request_event(), {})

        assert "Authorization" not in event["request"]["headers"]
        assert "Cookie" not in event["request"]["headers"]
        assert "cookies" not in event["request"]
        assert event["request"]["headers"]["Content-Type"] == "application/json"

    def test_hides_the_booking_token_in_the_url(self) -> None:
        """Anyone holding that link could book the appointment"""
        event = scrub_event(request_event(), {})

        assert BOOKING_TOKEN not in str(event)
        assert event["request"]["url"] == (
            "https://turnos-medicos.up.railway.app/api/appointment/book/[Filtered]/"
        )

    def test_leaves_events_without_a_request_alone(self) -> None:
        event = {"message": "find_appointments finished"}

        assert scrub_event(dict(event), {}) == event


class TestSentryOptions:
    def test_sends_no_personal_data_nor_request_bodies(self) -> None:
        options = sentry_options_from({})

        assert options["send_default_pii"] is False
        assert options["max_request_body_size"] == "never"
        assert options["before_send"] is scrub_event
        assert options["before_send_transaction"] is scrub_event

    def test_samples_a_tenth_of_traces_and_profiles(self) -> None:
        options = sentry_options_from({})

        assert options["traces_sample_rate"] == 0.1
        assert options["profile_session_sample_rate"] == 0.1

    def test_sample_rates_come_from_the_environment(self) -> None:
        options = sentry_options_from(
            {
                "SENTRY_TRACES_SAMPLE_RATE": "0.5",
                "SENTRY_PROFILE_SESSION_SAMPLE_RATE": "0",
            }
        )

        assert options["traces_sample_rate"] == 0.5
        assert options["profile_session_sample_rate"] == 0.0

    def test_filters_local_variables_holding_secrets(self) -> None:
        """
        Stack traces carry each frame's local variables; these names hold
        tokens, passwords and patients' document numbers in this code base.
        """
        secrets = {
            "access_token": "eyJ.token",
            "auth_header": "Bearer eyJ.token",
            "management_token": "mgmt",
            "booking_token": BOOKING_TOKEN,
            "token": "t",
            "password": "p",
            "docid": "30123456",
        }
        event: dict[str, Any] = {
            "exception": {
                "values": [
                    {
                        "stacktrace": {
                            "frames": [
                                {"vars": {**secrets, "patient": {"docid": "301"}}}
                            ]
                        }
                    }
                ]
            }
        }

        sentry_options_from({})["event_scrubber"].scrub_event(event)

        frame_vars = event["exception"]["values"][0]["stacktrace"]["frames"][0]["vars"]
        for name in secrets:
            assert is_filtered(frame_vars[name]), name
        assert is_filtered(frame_vars["patient"]["docid"])


def is_filtered(value: Any) -> bool:
    """The SDK swaps a secret for a value that Sentry shows as [Filtered]"""
    return bool(getattr(value, "value", value) == "[Filtered]")
