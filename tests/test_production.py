import pytest

import monitoring
import security
from config import DEFAULT_SECRET_KEY, normalize_database_url, validate_settings
from scripts import wait_for_db

# --- Security headers ---


def test_security_headers_are_added(client):
    response = client.get("/")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Permissions-Policy" in response.headers


def test_security_headers_are_added_to_error_responses(client):
    response = client.get("/expenses/999")

    assert response.status_code == 404
    assert response.headers["X-Frame-Options"] == "DENY"


def test_hsts_is_not_sent_in_development(client):
    assert "Strict-Transport-Security" not in client.get("/").headers


def test_hsts_is_sent_in_production(client, monkeypatch):
    monkeypatch.setattr(security, "ENVIRONMENT", "production")

    response = client.get("/")

    assert response.headers["Strict-Transport-Security"] == security.HSTS_HEADER


# --- Settings validation ---


def test_production_refuses_the_default_secret_key():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        validate_settings(environment="production", secret_key=DEFAULT_SECRET_KEY)


def test_production_refuses_a_short_secret_key():
    with pytest.raises(RuntimeError):
        validate_settings(environment="production", secret_key="too-short")


def test_production_accepts_a_strong_secret_key():
    validate_settings(environment="production", secret_key="x" * 40)


def test_development_allows_the_default_secret_key():
    validate_settings(environment="development", secret_key=DEFAULT_SECRET_KEY)


# --- Database URL ---


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        (
            "postgresql://u:p@host/db?sslmode=require",
            "postgresql+psycopg://u:p@host/db?sslmode=require",
        ),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("sqlite:///./expenses.db", "sqlite:///./expenses.db"),
    ],
)
def test_database_url_is_normalized(given, expected):
    assert normalize_database_url(given) == expected


# --- Sentry ---


def test_sentry_is_off_without_a_dsn(monkeypatch):
    calls = []
    monkeypatch.setattr(monitoring.sentry_sdk, "init", lambda **kwargs: calls.append(kwargs))

    assert monitoring.init_sentry(dsn="") is False
    assert calls == []


def test_sentry_starts_without_sending_personal_data(monkeypatch):
    calls = []
    monkeypatch.setattr(monitoring.sentry_sdk, "init", lambda **kwargs: calls.append(kwargs))

    started = monitoring.init_sentry(
        dsn="https://key@example.ingest.sentry.io/1", environment="production"
    )

    assert started is True
    assert calls[0]["environment"] == "production"
    assert calls[0]["send_default_pii"] is False
    assert calls[0]["max_request_body_size"] == "never"


# --- Waiting for the database ---


def test_wait_for_db_succeeds_when_the_database_is_up(monkeypatch):
    monkeypatch.setattr(wait_for_db, "DATABASE_URL", "sqlite://")

    assert wait_for_db.main() == 0


def test_wait_for_db_gives_up_when_the_database_is_down(monkeypatch):
    monkeypatch.setattr(wait_for_db, "DATABASE_URL", "sqlite:////no/such/folder/db.sqlite")
    monkeypatch.setattr(wait_for_db, "ATTEMPTS", 2)
    monkeypatch.setattr(wait_for_db, "DELAY_SECONDS", 0)

    assert wait_for_db.main() == 1
