"""Application settings, read from environment variables.

The defaults are for running the app directly on your computer.
In Docker, docker-compose.yml and the .env file provide the real values.
"""

import os

# SQLite file locally; PostgreSQL inside Docker.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./expenses.db")

# Empty means the cache is turned off and the app works without Redis.
REDIS_URL = os.getenv("REDIS_URL", "")
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "60"))

# Must be overridden in production. The default only exists so local development works.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
