"""Wait until the database accepts connections.

In Docker and on hosting platforms, the app can start before the database is
ready. Running migrations too early would fail, so the entrypoint calls this
script first. It retries for about a minute, then gives up with exit code 1.
"""

import sys
import time

from sqlalchemy import create_engine, text

from config import DATABASE_URL

ATTEMPTS = 30
DELAY_SECONDS = 2


def main() -> int:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            print("Database is ready.")
            return 0
        except Exception as error:
            print(f"Database not ready (attempt {attempt}/{ATTEMPTS}): {type(error).__name__}")
            time.sleep(DELAY_SECONDS)
        finally:
            engine.dispose()
    print("Database did not become ready in time.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
