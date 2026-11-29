from typing import Any
from unittest.mock import MagicMock, patch

import requests

from sanatorio_allende.services.ntfy import send_ntfy


def ntfy_response(status_code: int, text: str = "") -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.ok = status_code < 400
    response.text = text
    return response


class TestSendNtfy:
    @patch("sanatorio_allende.services.ntfy.requests.post")
    def test_publishes_title_and_message_to_the_topic(self, mock_post: Any) -> None:
        mock_post.return_value = ntfy_response(200)

        result = send_ntfy("turnos-david", "¡Nuevo turno! - BITAR", "Traumatología")

        assert result.success
        # JSON publishing at the server root keeps accents intact, unlike headers
        assert mock_post.call_args[0][0] == "https://ntfy.sh"
        body = mock_post.call_args[1]["json"]
        assert body["topic"] == "turnos-david"
        assert body["title"] == "¡Nuevo turno! - BITAR"
        assert body["message"] == "Traumatología"

    @patch("sanatorio_allende.services.ntfy.requests.post")
    def test_rejected_publish_reports_ntfys_reason(self, mock_post: Any) -> None:
        mock_post.return_value = ntfy_response(
            429, '{"code":42901,"error":"limit reached"}'
        )

        result = send_ntfy("turnos-david", "title", "message")

        assert not result.success
        assert "429" in (result.error or "")
        assert "limit reached" in (result.error or "")

    @patch("sanatorio_allende.services.ntfy.requests.post")
    def test_unreachable_server_is_reported_not_raised(self, mock_post: Any) -> None:
        mock_post.side_effect = requests.ConnectionError("no route to host")

        result = send_ntfy("turnos-david", "title", "message")

        assert not result.success
        assert "no route to host" in (result.error or "")
