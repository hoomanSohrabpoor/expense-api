FROM python:3.13-slim

# Do not write .pyc files, and show logs immediately.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first, so Docker can reuse this layer
# when only the source code changes.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Compile translations, then run as a normal user instead of root.
RUN python -m babel.messages.frontend compile -d locales -D messages \
    && useradd --create-home appuser \
    && chown -R appuser /app
USER appuser

EXPOSE 8000

# Apply database migrations, then start the server.
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000"]
