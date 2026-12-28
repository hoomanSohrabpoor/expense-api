# syntax=docker/dockerfile:1

# Multi-stage build: the "builder" stage installs dependencies and compiles
# translations; the final "runtime" stage copies only the results. Tools and
# temporary files used during the build never reach the production image.
# See docs/dockerfile-multi-stage.md for the comparison with a single-stage build.

# ---------- Stage 1: builder ----------
FROM python:3.13-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install dependencies into a virtual environment, so they can be copied
# to the runtime stage as one folder. The venv is created WITHOUT its own pip:
# the base image already has pip, and a second copy would only make the final
# image bigger. The builder's pip installs into the venv with --python
# (a general option, so it must come before the "install" subcommand).
RUN python -m venv --without-pip /opt/venv

WORKDIR /build
COPY requirements.txt .
RUN pip --python /opt/venv/bin/python install -r requirements.txt
ENV PATH="/opt/venv/bin:$PATH"

# Compile translations (.po -> .mo) here, so the runtime stage only receives the result.
COPY locales ./locales
RUN python -m babel.messages.frontend compile -d locales -D messages


# ---------- Stage 2: runtime ----------
FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# A fixed non-root user, so the app never runs as root.
RUN useradd --create-home --uid 10001 appuser

WORKDIR /app

# Only the finished pieces come from the builder.
COPY --from=builder /opt/venv /opt/venv
COPY --chown=appuser:appuser . .
COPY --from=builder --chown=appuser:appuser /build/locales ./locales
RUN chmod +x entrypoint.sh

USER appuser

EXPOSE 8000

# Docker marks the container unhealthy if /health stops answering.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD ["python", "scripts/healthcheck.py"]

# Wait for the database, run migrations, then start Uvicorn (see entrypoint.sh).
ENTRYPOINT ["./entrypoint.sh"]
