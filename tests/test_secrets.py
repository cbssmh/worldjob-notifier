import pytest
import requests

import health
import notifier


SECRET = "https://discord.test/api/webhooks/1/SECRET-TOKEN"


@pytest.mark.parametrize("status", [404, 500])
def test_discord_http_error_hides_webhook(monkeypatch, status):
    class Response:
        status_code = status

    monkeypatch.setattr(notifier, "DISCORD_WEBHOOK_URL", SECRET)
    monkeypatch.setattr(notifier.requests, "post", lambda *a, **k: Response())
    with pytest.raises(RuntimeError) as error:
        notifier.send_discord_message("x")
    assert "SECRET" not in str(error.value)


def test_discord_connection_error_hides_webhook(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError(f"cannot reach {SECRET}")

    monkeypatch.setattr(notifier.requests, "post", fail)
    with pytest.raises(RuntimeError) as error:
        notifier.send_discord_message("x")
    assert "SECRET" not in str(error.value)
    assert error.value.__suppress_context__


def test_health_failure_never_raises_or_leaks(monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise requests.ConnectionError(f"cannot reach {SECRET}")

    monkeypatch.setattr(health, "HEALTHCHECK_URL", SECRET)
    monkeypatch.setattr(health.requests, "get", fail)
    health.report_success()
    assert "SECRET" not in capsys.readouterr().out
