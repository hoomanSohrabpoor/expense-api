#!/bin/sh
# Container entrypoint: wait for the database, apply migrations, start the server.
set -e

echo "Waiting for the database..."
python -m scripts.wait_for_db

echo "Applying database migrations..."
python -m alembic upgrade head

# Trust the HTTPS information (X-Forwarded-Proto) sent by the platform proxy, so the
# app knows the original request was HTTPS. Set through the environment rather than
# a command-line flag, so the "*" is never expanded by a shell.
export FORWARDED_ALLOW_IPS="${FORWARDED_ALLOW_IPS:-*}"

echo "Starting the server on port ${PORT:-8000} with ${WEB_CONCURRENCY:-2} workers..."
# exec replaces this shell with the server, so it becomes process 1 and receives
# the stop signal from Docker directly and can shut down cleanly.
#   --proxy-headers: read the client address and scheme from the proxy headers.
#   --no-server-header: do not reveal the server software in responses.
exec python -m uvicorn main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-2}" \
    --proxy-headers \
    --no-server-header
