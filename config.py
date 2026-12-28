"""Application settings, read from environment variables.

The defaults are for running the app directly on your computer.
In Docker and in production, environment variables provide the real values.
"""

import os

DEFAULT_SECRET_KEY = "dev-secret-key-change-me-in-production"

# "development" or "production". Production turns on stricter checks and HSTS.
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()


def normalize_database_url(url: str) -> str:
    """Make PostgreSQL URLs use the psycopg driver.

    Hosting providers (Render, Neon, Heroku) give URLs that start with
    "postgres://" or "postgresql://". SQLAlchemy needs to know the driver,
    so both are turned into "postgresql+psycopg://". Other URLs are unchanged.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


# SQLite file locally; PostgreSQL in Docker and production.
DATABASE_URL = normalize_database_url(os.getenv("DATABASE_URL", "sqlite:///./expenses.db"))

# Empty means the cache is turned off and the app works without Redis.
REDIS_URL = os.getenv("REDIS_URL", "")
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "60"))

# Signs the JWT tokens. The default only exists so local development works.
SECRET_KEY = os.getenv("SECRET_KEY", DEFAULT_SECRET_KEY)

# Comma-separated host names the app answers to, e.g. "expense-api.onrender.com".
# "*" accepts any host.
ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "*").split(",") if h.strip()]

# Error monitoring. Empty SENTRY_DSN turns Sentry off.
SENTRY_DSN = os.getenv("SENTRY_DSN", "")
SENTRY_TRACES_SAMPLE_RATE = float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1"))


def validate_settings(environment: str = ENVIRONMENT, secret_key: str = SECRET_KEY) -> None:
    """Refuse to start in production with unsafe settings."""
    if environment != "production":
        return
    if secret_key == DEFAULT_SECRET_KEY or len(secret_key) < 32:
        raise RuntimeError(
            "SECRET_KEY must be set to a random value of at least 32 characters in production."
        )
