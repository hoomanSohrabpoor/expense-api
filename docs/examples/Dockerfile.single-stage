FROM python:3.13-slim

# Do not write .pyc files, show logs immediately, keep pip quiet and cache-free.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first, so Docker reuses this layer when only code changes.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Compile translations, make the entrypoint executable, and create a non-root user.
RUN python -m babel.messages.frontend compile -d locales -D messages \
    && chmod +x entrypoint.sh \
    && useradd --create-home --uid 10001 appuser \
    && chown -R appuser /app
USER appuser

EXPOSE 8000

# Docker marks the container unhealthy if /health stops answering.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD ["python", "scripts/healthcheck.py"]

# Wait for the database, run migrations, then start Uvicorn (see entrypoint.sh).
ENTRYPOINT ["./entrypoint.sh"]
