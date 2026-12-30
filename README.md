# Expense Management API

[![CI/CD](https://github.com/hoomanSohrabpoor/expense-api/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/hoomanSohrabpoor/expense-api/actions/workflows/ci-cd.yml)

A REST API for managing expenses, built with **FastAPI** and ready to run with **Docker**.

It covers the core parts of a real backend: CRUD endpoints, request/response validation with **Pydantic**, a relational database with **SQLAlchemy** and **Alembic** migrations, **JWT** authentication stored in **HttpOnly cookies**, **multi-language** responses (English and Persian), **Redis** caching, and a **Docker** setup with PostgreSQL.

---

Version history: [`CHANGELOG.md`](CHANGELOG.md).

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Running the App](#running-the-app)
- [Configuration](#configuration)
- [Running with Docker](#running-with-docker)
- [Production Deployment (Render)](#production-deployment-render)
- [CI/CD Pipeline](#cicd-pipeline)
- [API Endpoints](#api-endpoints)
- [Validation](#validation)
- [Database](#database)
- [Caching (Redis)](#caching-redis)
- [Authentication (JWT + HttpOnly Cookies)](#authentication-jwt--httponly-cookies)
- [Multi-language Support (i18n)](#multi-language-support-i18n)
- [Error Handling](#error-handling)
- [Testing](#testing)
- [Load Testing (Locust)](#load-testing-locust)
- [Code Quality (Lint and Format)](#code-quality-lint-and-format)
- [Architecture](#architecture)
- [Known Limitations](#known-limitations)

---

## Features

- **CRUD for expenses** — create, list, read, update, and delete
- **Per-user data** — expense endpoints require login, and every user sees and changes only their own expenses
- **Proper HTTP status codes** — `201` on create, `404` when an expense is not found, `401` on auth failures
- **Validation with Pydantic** — separate input (`ExpenseIn`) and output (`ExpenseOut`) models, field constraints, and regex checks
- **Relational database** — SQLite with SQLAlchemy ORM and One-to-Many relationships
- **Database migrations** — managed with Alembic
- **JWT authentication** — short-lived access token and long-lived refresh token in secure HttpOnly cookies, with refresh token rotation and real logout (old tokens are revoked)
- **Multi-language responses** — English and Persian, detected from a query parameter or the `Accept-Language` header
- **Structured error handling** — custom exception classes and one exception handler that returns every error, including validation errors, in the same JSON shape
- **Automated tests** — 88 tests with pytest and TestClient, covering error paths, success paths, access control, and caching
- **Docker** — Dockerfile and docker-compose with PostgreSQL and Redis, configured through environment variables
- **Redis cache** — expense reads are cached and cleared on every change; the app still works if Redis is down
- **CI/CD** — GitHub Actions runs lint, tests and a full Docker stack test on every push, and deploys master to Render
- **Production ready** — entrypoint script, security headers, HSTS, Sentry monitoring, and a Render Blueprint
- **Load testing** — Locust scenarios for normal and stress load, with recorded results
- **Lint and format** — consistent code style enforced with Ruff, with an optional pre-commit hook

---

## Tech Stack

| Area | Tool |
|---|---|
| Web framework | FastAPI |
| Server | Uvicorn |
| Validation | Pydantic |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Database | SQLite (local), PostgreSQL (Docker) |
| Cache | Redis |
| JWT | PyJWT |
| Password hashing | passlib + bcrypt |
| Translations | gettext + Babel |
| Testing | pytest + TestClient |
| Load testing | Locust |
| Containers | Docker + Docker Compose |
| Monitoring | Sentry |
| Hosting | Render (+ Neon PostgreSQL) |
| CI/CD | GitHub Actions |
| Lint and format | Ruff |

---

## Project Structure

```
expense-api/
├── alembic/                  # database migrations
│   └── versions/             # migration files
├── .github/workflows/
│   └── ci-cd.yml             # CI/CD pipeline
├── docs/                     # documentation
│   ├── database-schema.drawio
│   ├── database-schema.drawio.png
│   ├── dockerfile-multi-stage.md        # single-stage vs multi-stage research
│   ├── monolith-vs-microservices.md     # architecture comparison and decision
│   └── examples/Dockerfile.single-stage # previous Dockerfile, kept for comparison
├── locales/                  # translation files
│   ├── en/LC_MESSAGES/       # English (messages.po / messages.mo)
│   └── fa/LC_MESSAGES/       # Persian (messages.po / messages.mo)
├── main.py                   # FastAPI app and all endpoints
├── config.py                 # settings read from environment variables
├── database.py               # database engine, session, Base
├── models.py                 # SQLAlchemy models (tables)
├── auth.py                   # password hashing and JWT helpers
├── i18n.py                   # translation loading and language detection
├── exceptions.py             # custom error classes
├── cache.py                  # optional Redis cache
├── security.py               # security headers (HSTS and others)
├── monitoring.py             # Sentry setup
├── scripts/
│   ├── wait_for_db.py        # waits until the database accepts connections
│   └── healthcheck.py        # container health check
├── tests/                    # automated tests
│   ├── conftest.py           # test client with a clean database and a fake Redis
│   ├── test_exceptions.py    # tests for the error classes
│   ├── test_expenses.py      # tests for the expense endpoints
│   ├── test_cache.py         # tests for the Redis cache
│   ├── test_production.py    # tests for security, settings, Sentry, DB wait
│   └── test_auth.py          # tests for the auth endpoints
├── Dockerfile                # multi-stage image build
├── entrypoint.sh             # container start: wait for DB, migrate, start server
├── render.yaml               # Render Blueprint (production deployment)
├── docker-compose.yml        # api + PostgreSQL + Redis
├── .dockerignore             # files kept out of the image
├── .env.example             # template for the .env file
├── .gitattributes           # keeps Docker files with Linux line endings
├── requirements.txt          # app dependencies (pinned versions)
├── loadtest/                 # load tests
│   ├── locustfile.py         # simulated users and their tasks
│   ├── locust.conf           # default run settings
│   ├── RESULTS.md            # recorded results and findings
│   └── results/              # raw CSV results
├── alembic.ini               # Alembic configuration
├── pyproject.toml            # Ruff and pytest settings
├── .pre-commit-config.yaml   # runs Ruff automatically before each commit
├── requirements-dev.txt      # development tools (Ruff, pre-commit, pytest, httpx, Locust)
├── CHANGELOG.md              # version history
└── README.md
```

---

## Installation

**1. Clone the repository**

```bash
git clone https://github.com/hoomanSohrabpoor/expense-api.git
cd expense-api
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

> `bcrypt` is pinned to `4.0.1` because `passlib 1.7.4` is not compatible with `bcrypt 5.x` (it fails with `password cannot be longer than 72 bytes`).

**3. Create the database**

```bash
alembic upgrade head
```

**4. Compile the translation files**

```bash
python -m babel.messages.frontend compile -d locales -D messages
```

---

## Running the App

```bash
uvicorn main:app --reload
```

If `uvicorn` is not found on Windows, use:

```bash
python -m uvicorn main:app --reload
```

Then open:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

---

## Configuration

All settings are read from **environment variables** in `config.py`, so the same code runs on your computer and in Docker without changes.

| Variable | Default (local) | In Docker | Purpose |
|---|---|---|---|
| `DATABASE_URL` | `sqlite:///./expenses.db` | PostgreSQL URL | Which database to use |
| `REDIS_URL` | empty (cache off) | `redis://redis:6379/0` | Where Redis is; empty turns the cache off |
| `CACHE_TTL_SECONDS` | `60` | from `.env` | How long cached responses live |
| `SECRET_KEY` | a development key | from `.env` | Signs the JWT tokens |
| `ENVIRONMENT` | `development` | `development` | `production` enables strict checks and HSTS |
| `SENTRY_DSN` | empty (off) | from `.env` | Sentry project address; empty turns monitoring off |
| `SENTRY_TRACES_SAMPLE_RATE` | `0.1` | from `.env` | Share of requests traced for performance |
| `ALLOWED_HOSTS` | `*` | from `.env` | Host names the app answers to |
| `PORT` | `8000` | `8000` | Port the server listens on (set by Render) |
| `WEB_CONCURRENCY` | `2` | `2` | Number of Uvicorn worker processes |

> The default `SECRET_KEY` is only for local development. With `ENVIRONMENT=production`, the app **refuses to start** unless `SECRET_KEY` is set to a random value of at least 32 characters.
>
> Database URLs that start with `postgres://` or `postgresql://` (as given by Render, Neon and Heroku) are converted automatically to use the `psycopg` driver.

Alembic reads the same `DATABASE_URL`, so migrations always run against the same database as the app.

---

## Running with Docker

### Services

| Service | Image | Role |
|---|---|---|
| `api` | built from `Dockerfile` | The FastAPI app |
| `db` | `postgres:17-alpine` | PostgreSQL database |
| `redis` | `redis:7-alpine` | Cache |

### Start

```bash
cp .env.example .env        # then edit .env and set real values
docker compose up --build
```

Then open http://localhost:8000/docs, or check http://localhost:8000/health:

```json
{"status": "ok", "database": "ok", "cache": "ok"}
```

### What happens on start

1. `db` and `redis` start. Each has a **healthcheck**.
2. `api` waits until both are healthy (`depends_on: condition: service_healthy`).
3. `api` runs `entrypoint.sh`, which waits for the database, runs `alembic upgrade head`, and starts Uvicorn on port 8000.

### Useful commands

```bash
docker compose logs -f api   # follow the app logs
docker compose down          # stop everything (data is kept)
docker compose down -v       # stop and DELETE the database volume
```

PostgreSQL data is stored in the `postgres_data` volume, so it survives `docker compose down` and restarts.

### Files

| File | Purpose |
|---|---|
| `Dockerfile` | Builds the app image: installs `requirements.txt`, compiles translations, runs as a non-root user |
| `docker-compose.yml` | Defines the three services, their healthchecks, and how they connect |
| `.dockerignore` | Keeps `.env`, the local database, caches, tests, and docs out of the image |
| `.env.example` | Template for `.env`. The real `.env` holds secrets and is ignored by git |
| `.gitattributes` | Keeps Docker files with Linux line endings when the repository is checked out on Windows |

### Design notes

- **Layer caching:** `requirements.txt` is copied and installed before the source code. Changing code does not reinstall every package.
- **Non-root user:** the app runs as `appuser`, which limits the damage if the app is compromised.
- **Service names as hostnames:** inside Docker, the app reaches the database at `db` and Redis at `redis`, not `localhost`.
- **Secrets stay out of git:** passwords and the secret key live only in `.env`.

> **Network note:** the images are downloaded from Docker Hub. If Docker Hub is not reachable from your network, configure a registry mirror in Docker's settings.

---

## Production Deployment (Render)

The app is set up to run on **[Render](https://render.com)** as a Docker web service.

### Architecture

```
               HTTPS (TLS by Render)
 client  ───────────────────────────►  Render web service (Docker)
                                         │  entrypoint.sh → Uvicorn (2 workers)
                                         ├──► Render Key Value (Redis)   cache, private network
                                         ├──► Neon PostgreSQL            data, SSL connection
                                         └──► Sentry                     errors and traces
```

### Production files

| File | Purpose |
|---|---|
| `Dockerfile` | Multi-stage production image: pinned dependencies, non-root user, `HEALTHCHECK`, `ENTRYPOINT` |
| `entrypoint.sh` | Runs on every container start (see below) |
| `scripts/wait_for_db.py` | Retries the database connection for about a minute |
| `scripts/healthcheck.py` | Container health check, using only the standard library |
| `render.yaml` | Render Blueprint: the web service and the Redis cache |
| `security.py` | Security headers |
| `monitoring.py` | Sentry setup |

### Entrypoint

`entrypoint.sh` runs these steps, and stops at the first error (`set -e`):

1. **Wait for the database.** In the cloud, the app can start before the database is reachable. Running migrations too early would fail.
2. **Apply migrations** with `alembic upgrade head`, so the schema always matches the code.
3. **Start Uvicorn** with `exec`, on `$PORT`, with `$WEB_CONCURRENCY` workers. `exec` makes Uvicorn process 1, so it receives the stop signal directly and shuts down cleanly.

### Security and SSL

| Area | What is done |
|---|---|
| **HTTPS / TLS** | Render issues and renews the TLS certificate automatically and redirects HTTP to HTTPS |
| **HSTS** | In production, `Strict-Transport-Security` tells browsers to use HTTPS only, for two years |
| **Database connection** | The Neon URL includes `sslmode=require`, so data to the database is encrypted too |
| **Proxy headers** | Uvicorn trusts `X-Forwarded-Proto` from Render, so the app knows requests came over HTTPS |
| **Security headers** | `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` on every response |
| **Server header** | Removed (`--no-server-header`), so the server software is not revealed |
| **Secrets** | Only in environment variables. `SECRET_KEY` is generated by Render; `DATABASE_URL` and `SENTRY_DSN` are entered in the dashboard (`sync: false`) and never stored in git |
| **Startup check** | In production the app refuses to start with the default or a short `SECRET_KEY` |
| **Container** | Runs as a non-root user (`uid 10001`) |
| **Redis** | `ipAllowList: []` makes the cache reachable only from inside Render's private network |
| **Cookies** | `HttpOnly`, `Secure`, `SameSite=lax` (see Authentication) |
| **Host check** | `ALLOWED_HOSTS` can restrict which host names the app answers to |

### Monitoring with Sentry

When `SENTRY_DSN` is set, Sentry records:

- **Unexpected errors (5xx)** with the full stack trace, the endpoint, and the environment. Expected errors such as `404 expense_not_found` are not reported, because they are normal behavior.
- **Performance traces** for 10% of requests (`SENTRY_TRACES_SAMPLE_RATE=0.1`), showing slow endpoints and database queries.

Personal data is never sent: `send_default_pii=False` keeps out IP addresses and cookies (which hold the JWT tokens), and `max_request_body_size="never"` keeps out request bodies (which hold passwords).

Render also checks `GET /health` continuously and restarts the service if it stops answering.

### Deploy steps

1. **Database (Neon):** create a free project at [neon.tech](https://neon.tech) and copy the connection string (it ends with `?sslmode=require`).
2. **Sentry:** create a free project at [sentry.io](https://sentry.io) (platform: FastAPI) and copy the DSN.
3. **Render:** in the dashboard choose **New > Blueprint**, connect this GitHub repository, and select the branch.
4. Render reads `render.yaml` and asks for `DATABASE_URL` and `SENTRY_DSN`. Paste the two values and click **Apply**.
5. Render builds the image and starts it. `entrypoint.sh` creates the tables in Neon.
6. Open `https://<your-service>.onrender.com/health`. It should return `{"status": "ok", "database": "ok", "cache": "ok"}`.
7. Optional: set `ALLOWED_HOSTS` to the service host name, for example `expense-api-abcd.onrender.com`.

> On the free plan the service sleeps after 15 minutes without traffic, so the first request after a break takes about a minute.

---

## CI/CD Pipeline

Every push and pull request runs the pipeline in [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml). Each job starts only if the previous one passed, so broken code never reaches production.

```
lint  ──►  test  ──►  docker  ──►  deploy (master only)
```

| Job | What it does |
|---|---|
| **lint** | `ruff check` and `ruff format --check` |
| **test** | Installs the app and runs all pytest tests |
| **docker** | Builds the image, starts the **real stack** (API + PostgreSQL + Redis) with `docker compose up --wait`, and runs a smoke test: health check, create and read an expense (database, then cache), the translated 404, and the security headers. It also measures the single-stage and multi-stage image sizes |
| **deploy** | Only for pushes to `master`: calls the Render deploy hook, then waits until `/health` on the live site answers |

### Continuous integration

- Runs on every branch and every pull request, so problems are found before merging.
- A newer push to the same branch cancels the older run (`concurrency`), which saves time.
- If the stack fails to start, the job prints all container logs to help debugging.
- The workflow only has read access to the repository (`permissions: contents: read`).

### Continuous deployment

- Render's own auto-deploy is turned off (`autoDeploy: false` in `render.yaml`), so **only the pipeline** releases new versions, and only after every check has passed.
- The deploy job uses the GitHub environment `production`, which can be protected with required reviewers.
- Secrets live in GitHub, never in the repository:

| Name | Type | Value |
|---|---|---|
| `RENDER_DEPLOY_HOOK_URL` | Secret | Render dashboard > service > Settings > Deploy Hook |
| `PRODUCTION_URL` | Variable | The live URL, for example `https://expense-api-abcd.onrender.com` |

If they are not set, the deploy job skips those steps with a warning instead of failing.

### Multi-stage Docker build

The `Dockerfile` uses two stages: a **builder** that installs dependencies into a virtual environment and compiles translations, and a slim **runtime** stage that receives only the results. The pipeline measured:

| Build | Image size |
|---|---|
| Single-stage (previous) | 86 MB |
| Multi-stage, first attempt | 89 MB |
| Multi-stage (current) | 86 MB |

The final multi-stage image is **the same size** as the single-stage one. The first attempt was bigger because the builder's virtual environment contained its own copy of pip, which the runtime base image already has; creating the venv with `--without-pip` fixed it. All dependencies here are prebuilt wheels, so the gain is small; it becomes large when a dependency must be compiled.

The full comparison of the two approaches is in [`docs/dockerfile-multi-stage.md`](docs/dockerfile-multi-stage.md).

---

## API Endpoints

### General

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Welcome message (translated) |
| GET | `/health` | Database and cache status |

### Expenses

| Method | Endpoint | Description | Success |
|---|---|---|---|
| POST | `/expenses` | Create a new expense | `201` |
| GET | `/expenses` | Get all expenses | `200` |
| GET | `/expenses/{id}` | Get one expense by ID | `200` |
| PUT | `/expenses/{id}` | Update an expense | `200` |
| DELETE | `/expenses/{id}` | Delete an expense | `200` |

All expense endpoints **require login** (the `access_token` cookie) and work only on the logged-in user's own expenses. Without a valid login they return `401`. Requesting an expense that does not exist, or that belongs to another user, returns `404`.

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/register` | Create a new user |
| POST | `/login` | Check credentials and set auth cookies |
| POST | `/refresh` | Get new access and refresh tokens using the refresh token |
| POST | `/logout` | Revoke all of the user's tokens and clear the auth cookies |

**Example request body for `POST /expenses`:**

```json
{
  "description": "lunch",
  "amount": 25.5,
  "category": "food"
}
```

**Example response:**

```json
{
  "id": 1,
  "description": "lunch",
  "amount": 25.5,
  "category": "food"
}
```

---

## Validation

Input is validated automatically by Pydantic. Invalid input returns `422` in the [structured error format](#error-handling) before it reaches the endpoint code.

### Expense (`ExpenseIn`)

| Field | Type | Rule |
|---|---|---|
| `description` | string | Required, 1–100 characters |
| `amount` | float | Must be greater than 0 |
| `category` | string | Letters only — regex `^[a-zA-Z]+$` |

### Register (`UserRegister`)

| Field | Type | Rule |
|---|---|---|
| `name` | string | 1–50 characters |
| `username` | string | 3–30 characters |
| `password` | string | At least 6 characters |

Input and output use **separate models**: the client sends `ExpenseIn` (no `id`), and the API returns `ExpenseOut` (with the generated `id`). `response_model` guarantees the shape of every response.

---

## Database

Locally the app uses **SQLite** (`expenses.db`). In Docker it uses **PostgreSQL**. Both are chosen by `DATABASE_URL` (see [Configuration](#configuration)), and both are created by the same Alembic migrations.

The schema is documented in the `docs/` folder:

- `docs/database-schema.drawio` — editable diagram (open it at [app.diagrams.net](https://app.diagrams.net))
- `docs/database-schema.drawio.png` — image

![Database schema](docs/database-schema.drawio.png)

### Tables

| Table | Columns |
|---|---|
| `users` | id (PK), name, username (unique), hashed_password, token_version |
| `categories` | id (PK), name |
| `expenses` | id (PK), description, amount, user_id (FK → users, required, indexed), category_id (FK → categories) |

### Relationships

- One **user** has many **expenses**
- One **category** has many **expenses**

Both are One-to-Many, defined with `ForeignKey` on the `expenses` table and `relationship(..., back_populates=...)` on both sides.

Every expense must have an owner (`user_id` is `NOT NULL`), and `user_id` has an index because every expense query filters by it.

### Migrations

Whenever `models.py` changes, create and apply a migration:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Migration history:

| Revision | Change |
|---|---|
| `c3c52fcff17c` | Create the `users`, `categories` and `expenses` tables |
| `2d03668316a7` | Add `username` and `hashed_password` to `users` |
| `5b7e2f9a1c4d` | Add `token_version` to `users`; make `expenses.user_id` required and indexed (expenses without an owner are removed first) |

The last migration uses `batch_alter_table`, because SQLite cannot change an existing column directly; Alembic rebuilds the table instead. On PostgreSQL it is a normal `ALTER TABLE`.

The database file (`expenses.db`) is in `.gitignore` and is not committed. The migration files in `alembic/versions/` **are** committed, because they are the history of the schema.

---

## Caching (Redis)

Expense reads are cached in Redis to reduce database work. The database is always the source of truth; the cache only makes reads faster.

### What is cached

| Request | Cache key | Cleared by |
|---|---|---|
| `GET /expenses` | `users:{user_id}:expenses` | create, update, delete by that user |
| `GET /expenses/{id}` | `users:{user_id}:expenses:{id}` | update or delete of that expense |

Every key includes the user ID, so cached data of one user is never returned to another user.

Each entry expires after `CACHE_TTL_SECONDS` (default 60 seconds).

### How it works (cache-aside)

```
GET  -> look in Redis -> found?   return it
                      -> missing? read the database, save in Redis, return it

POST / PUT / DELETE -> change the database -> delete the affected cache keys
```

Deleting the keys on every change means a client never sees stale data after a write.

### The cache is optional

- If `REDIS_URL` is empty, the cache is turned off.
- If Redis is unreachable, every cache call logs a warning and the request is served from the database. The app keeps working.
- `GET /health` reports the cache as `ok`, `disabled`, or `unavailable`.

---

## Authentication (JWT + HttpOnly Cookies)

### Token strategy

| Token | Lifetime | Purpose |
|---|---|---|
| Access token | 15 minutes | Used for normal API access |
| Refresh token | 7 days | Used only to get new tokens |

A short-lived access token limits the damage if it leaks. The refresh token renews the session without asking the user to log in again.

### Flow

```
POST /login     → checks password, sets access + refresh cookies
   ...access token expires after 15 minutes...
POST /refresh   → reads the refresh cookie, sets a new access cookie AND a new refresh cookie
POST /logout    → revokes every token of the user, then deletes both cookies
```

Protected endpoints use the `get_current_user` dependency. It reads the `access_token` cookie, checks the token, loads the user, and returns `401` if any step fails.

### Rotation and revocation

- **Rotation:** every call to `/refresh` returns a new refresh token as well, so a refresh token is short-lived in practice.
- **Revocation:** every user has a `token_version`, and every token carries the version it was created with (`ver` claim). Logout increases the version, so **all** earlier tokens of that user (on every device) stop working immediately, even before they expire.
- This needs one small database read per request, which is cheap compared with the protection it gives.

### Why cookies instead of the Authorization header?

- **XSS protection:** `HttpOnly` cookies cannot be read by JavaScript. A token in `localStorage` sent through the `Authorization` header can be stolen by any injected script.
- **Automatic handling:** the browser sends the cookie itself, so the token never passes through client-side JavaScript.
- **CSRF risk:** because cookies are sent automatically, cross-site request forgery is possible. This is reduced with `SameSite=lax`, and the refresh cookie is limited to the `/refresh` path.

### Cookie security settings

| Setting | Purpose |
|---|---|
| `httponly=True` | JavaScript cannot read the cookie (XSS protection) |
| `secure=True` | Cookie is sent only over HTTPS |
| `samesite="lax"` | Not sent on cross-site requests (CSRF protection) |
| `max_age` | Same as the token lifetime |
| `path="/refresh"` | Refresh token is sent only to the refresh endpoint |

> Because `secure=True` is set, browsers may not store the cookies when running locally over plain `http://`. This is expected; it works over HTTPS in production.

### Security notes

- Passwords are hashed with **bcrypt** and are never stored or returned in plain text.
- Each token has a `type` claim (`access` or `refresh`), so an access token cannot be used to refresh a session.
- Only `HS256` is accepted when a token is checked, so a token signed with another algorithm is rejected.
- Tokens are signed with `HS256`. Any change to a token makes its signature invalid.
- The login error is the same for a wrong username and a wrong password, so an attacker cannot find out which usernames exist.

### Auth errors

All auth errors use the structured format described in [Error Handling](#error-handling).

| Situation | Status | Code |
|---|---|---|
| Username already exists | `400` | `username_taken` |
| Wrong username or password | `401` | `invalid_credentials` |
| Refresh cookie missing | `401` | `refresh_token_missing` |
| Refresh token expired, changed, revoked, or wrong type | `401` | `invalid_refresh_token` |
| Expense endpoint called without login | `401` | `not_authenticated` |
| Access token expired, changed, revoked, or wrong type | `401` | `invalid_access_token` |

---

## Multi-language Support (i18n)

API messages are returned in the user's language. Supported languages: **English (`en`)** and **Persian (`fa`)**.

### How the language is chosen

In this order:

1. The `?lang=` query parameter — the user's explicit choice
2. The `Accept-Language` header — the browser's preference
3. The default language — `en`

```bash
curl "http://127.0.0.1:8000/?lang=fa"
curl -H "Accept-Language: fa-IR,fa;q=0.9" http://127.0.0.1:8000/
```

```json
{"message": "به API مدیریت هزینه خوش آمدید"}
```

If the header lists an unsupported language first (for example `de,fa;q=0.5`), it is skipped and the next supported one is used.

### How it works

- Texts are stored in gettext **`.po`** files (human-readable) and compiled to **`.mo`** files (read by Python).
- `i18n.py` loads all translations **once** at startup.
- `get_language` is a FastAPI dependency that detects the language for each request.
- `get_translator` depends on `get_language` and returns the translation function `_`.
- Endpoints receive it through dependency injection and wrap their messages:

```python
@app.get("/expenses/{expense_id}")
def get_expense(expense_id: int, _=Depends(get_translator)):
    if expense_id not in expenses:
        raise HTTPException(status_code=404, detail=_("Expense not found"))
    return expenses[expense_id]
```

### Adding a new language (example: German `de`)

1. Create the folder `locales/de/LC_MESSAGES/`.
2. Copy `locales/en/LC_MESSAGES/messages.po` into it.
3. Change the header line to `"Language: de\n"` and translate every `msgstr`. **Do not change any `msgid`.**
4. Compile:
   ```bash
   python -m babel.messages.frontend compile -d locales -D messages
   ```
5. Add the language to `i18n.py`:
   ```python
   SUPPORTED_LANGUAGES = ["en", "fa", "de"]
   ```
6. Restart the server.

### Adding a new message

1. Wrap the text in the code: `_("Your new message")`.
2. Add the same `msgid` with its `msgstr` to **every** `.po` file.
3. Compile again with the command above.

### Challenges and important notes

- **Compile after every change.** Python reads the `.mo` file, not the `.po` file. Editing a `.po` file has no effect until it is compiled.
- **`msgid` must match exactly.** A single different character means the translation is not found and the English text is returned.
- **Safe fallback.** With `fallback=True`, a missing translation returns the original English text instead of crashing.
- **UTF-8 is required.** Every `.po` file needs `charset=UTF-8` in its header for Persian characters.
- **Right-to-left text.** Persian is written right to left. Mixed with English words (like `API`), it can look out of order in a raw JSON view. The data is correct; displaying RTL text is the client's job.
- **Load once, not per request.** Reading translation files on every request would be slow.
- **Only user-facing text is translated.** Field names, error codes, and logs stay in English so clients and developers can depend on them.

---

## Error Handling

Errors are handled in one place instead of being built by hand inside every endpoint.

### Error response format

Every error the API raises returns the same JSON shape:

```json
{
  "status": 404,
  "code": "expense_not_found",
  "message": "Expense not found",
  "details": {"expense_id": 99}
}
```

| Field | Meaning |
|---|---|
| `status` | The HTTP status code, repeated in the body for convenience |
| `code` | A stable, machine-readable error name. It is **never translated**, so client apps can safely check it |
| `message` | A human-readable message, **translated** into the user's language |
| `details` | Extra information about the error (for example, which ID was not found) |

The same request with `?lang=fa`:

```json
{
  "status": 404,
  "code": "expense_not_found",
  "message": "هزینه پیدا نشد",
  "details": {"expense_id": 99}
}
```

### How it works

**1. Custom error classes** (`exceptions.py`)

All errors inherit from one base class, `AppError`. Each subclass only declares its status, code, and message:

```python
class ExpenseNotFoundError(AppError):
    status_code = 404
    code = "expense_not_found"
    message = "Expense not found"

    def __init__(self, expense_id: int):
        super().__init__(expense_id=expense_id)
        self.expense_id = expense_id
```

**2. Endpoints just raise the error**

```python
@app.get("/expenses/{expense_id}")
def get_expense(expense_id: int):
    if expense_id not in expenses:
        raise ExpenseNotFoundError(expense_id)
    return expenses[expense_id]
```

The endpoint does not build the response or translate the message. It only says *what* went wrong.

**3. One exception handler** (`main.py`)

```python
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    language = get_language(request, request.query_params.get("lang"))
    _ = translations[language].gettext
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": exc.status_code,
            "code": exc.code,
            "message": _(exc.message),
            "details": exc.details,
        },
    )
```

FastAPI calls this handler whenever any `AppError` subclass is raised. It decides the response format and translates the message.

### All errors

| Class | Status | Code | Used by |
|---|---|---|---|
| `ExpenseNotFoundError` | `404` | `expense_not_found` | `GET`, `PUT`, `DELETE /expenses/{id}` |
| `UsernameTakenError` | `400` | `username_taken` | `POST /register` |
| `InvalidCredentialsError` | `401` | `invalid_credentials` | `POST /login` |
| `RefreshTokenMissingError` | `401` | `refresh_token_missing` | `POST /refresh` |
| `InvalidRefreshTokenError` | `401` | `invalid_refresh_token` | `POST /refresh` |
| `NotAuthenticatedError` | `401` | `not_authenticated` | all `/expenses` endpoints |
| `InvalidAccessTokenError` | `401` | `invalid_access_token` | all `/expenses` endpoints |
| `InvalidRequestError` | `422` | `validation_error` | any request with invalid data |

Validation errors from Pydantic are converted by a handler for `RequestValidationError`, so they use the same format. Every invalid field is listed in `details`:

```json
{
  "status": 422,
  "code": "validation_error",
  "message": "Invalid request data",
  "details": {"errors": [{"field": "amount", "message": "Input should be greater than 0"}]}
}
```

The top-level `message` is translated; the per-field messages come from Pydantic and stay in English.

### Why this design

- **One response format.** Clients handle every error the same way.
- **One place to change.** To change the error format, edit only the handler, not every endpoint.
- **Clean endpoints.** Endpoints describe the problem; they do not format responses.
- **Separate code and message.** Apps check `code` (stable), and show `message` (translated) to the user.
- **Adding an error is easy.** Create a new `AppError` subclass, add its `message` to the `.po` files, and raise it. The handler already supports it.

### Adding a new error

1. Add a subclass to `exceptions.py`:
   ```python
   class CategoryNotFoundError(AppError):
       status_code = 404
       code = "category_not_found"
       message = "Category not found"
   ```
2. Add `"Category not found"` and its translation to every `.po` file, then compile them.
3. Raise it in the endpoint: `raise CategoryNotFoundError(category_id=category_id)`.

A test (`test_every_error_message_has_a_persian_translation`) fails automatically if step 2 is forgotten.

---

## Testing

Tests use **pytest** and FastAPI's **TestClient**, which sends requests to the app without running a real server.

### Setup and run

```bash
pip install -r requirements-dev.txt
pytest
```

Use `pytest -v` to see the name of every test.

### Test isolation

`tests/conftest.py` gives every test a **clean environment**:

- A fresh **in-memory SQLite database** replaces the real one through FastAPI's `dependency_overrides`. Tests never read or change `expenses.db`.
- The cache is **disabled** by default. The cache tests use a small `FakeRedis` class instead, so no Redis server is needed.

So tests do not depend on each other and can run in any order.

### What is tested (88 tests)

**Error cases** — the custom exception is raised and handled correctly:

- Requesting a missing expense returns `404` with the full structured error
- Deleting a missing expense returns `404` with an error message
- Updating a missing expense returns `404`
- An expense is not found after it is deleted
- The error message is translated with `?lang=fa` and with the `Accept-Language` header
- The error `code` is the same in every language
- Duplicate username returns `400`; wrong login returns `401`
- The login error is identical for a wrong password and an unknown user
- Refresh with no cookie, an invalid token, an **access** token, or a token signed with another algorithm returns `401`

**Access control:**

- Every expense endpoint returns `401` without login, and with an invalid access token
- A user only sees their own expenses in the list
- Another user's expense returns `404` for read, update and delete, and stays unchanged
- Cached data is never shared between users
- `/refresh` replaces both tokens (rotation)
- After logout, the old access token and the old refresh token are both rejected, and logging in again works

**Success cases** — the exception is **not** triggered on valid requests:

- Home, create, get, list, update, and delete expenses
- Register, login (both HttpOnly cookies are set), refresh, and logout

**Error classes** — unit tests for `exceptions.py`:

- `ExpenseNotFoundError` carries the right status, code, and ID
- Every error class has a Persian translation for its message

**Cache** — `tests/test_cache.py`:

- The expense list and single expenses are served from the cache
- Create, update, and delete clear the right cache keys
- The app keeps working when Redis is down
- `/health` reports `ok` and `unavailable` correctly

**Production** — `tests/test_production.py`:

- Security headers are on every response, including errors; HSTS only in production
- Production refuses the default or a short `SECRET_KEY`
- Hosting-provider database URLs are converted to the `psycopg` driver
- Sentry stays off without a DSN and never sends personal data
- `wait_for_db` succeeds when the database is up and gives up when it is down

**Validation:**

- Invalid input returns `422` in the structured format, listing every invalid field, with a translated message

### Checking that the tests really work

A test that always passes proves nothing. To confirm these tests catch real problems, the exception handler was temporarily disabled: **14 tests failed**. The same check was done for the cache: removing the cache clearing from `POST /expenses` made the matching test fail. With the code restored, all tests pass.

---

## Load Testing (Locust)

Load tests check how the API behaves when many users use it at the same time. They use **[Locust](https://locust.io/)**, which simulates users with Python code.

### Simulated users

| User type | Share | What it does |
|---|---|---|
| `ExpenseUser` | 80% | Registers and logs in once, then lists, reads, creates, updates and deletes its own expenses; also requests a missing expense and `/health` |
| `AuthUser` | 20% | Registers once, then logs in, refreshes its tokens (keeping the rotated refresh token), tries a wrong password, and logs out |

Inside each user, tasks have weights that match real use: listing and reading expenses happen far more often than deleting them.

Every request checks both the **status code and the response body**. For example, the missing-expense request only counts as a success if it returns `404` with `"code": "expense_not_found"`.

### Run

Start the API, then in another terminal:

```bash
pip install -r requirements-dev.txt
locust --config loadtest/locust.conf
```

`loadtest/locust.conf` runs headless: 30 users, 5 new users per second, for 1 minute, against `http://127.0.0.1:8000`. Override any value on the command line:

```bash
locust --config loadtest/locust.conf --users 100 --spawn-rate 10 --host https://your-app.example.com
```

To watch live charts in the browser instead, run `locust -f loadtest/locustfile.py` and open http://localhost:8089.

### Results

| Run | Users | Requests | Failures | Median | 95th % | Requests/s |
|---|---|---|---|---|---|---|
| Normal | 30 | 801 | 0 | 18 ms | 280 ms | 14.0 |
| Stress | 100 | 2,521 | 0 | 31 ms | 280 ms | 43.1 |

Main findings:

- **No errors** at 30 or 100 users.
- **Login and register are the slowest** (about 280 ms) because bcrypt is deliberately slow. They should be rate-limited.
- **`GET /expenses` slows down as data grows**, because it returns every expense. Pagination and the Redis cache fix this.
- **Writes slow down under load on SQLite**, which allows one writer at a time. PostgreSQL (used in Docker) handles this better.

Full analysis and per-endpoint numbers: [`loadtest/RESULTS.md`](loadtest/RESULTS.md). These results were recorded before expense endpoints required login; a short check after that change (30 users, 40 seconds, 600 requests) also had no failures.

---

## Code Quality (Lint and Format)

The project uses **[Ruff](https://docs.astral.sh/ruff/)** for both jobs:

| Job | What it does | Command |
|---|---|---|
| **Lint** | Finds problems: unused imports, undefined names, likely bugs, wrong import order | `ruff check .` |
| **Format** | Makes the code look the same everywhere: spacing, line length, quotes | `ruff format .` |

Ruff replaces three older tools (flake8 for linting, black for formatting, isort for import order) with one fast tool.

### Setup

```bash
pip install -r requirements-dev.txt
```

### Daily use

```bash
ruff check .          # show problems
ruff check . --fix    # fix the problems that can be fixed automatically
ruff format .         # reformat all files
ruff format . --check # only report files that need formatting (good for CI)
```

If `ruff` is not found on Windows, use `python -m ruff` instead.

### Configuration

All settings are in `pyproject.toml`:

- **Line length:** 100 characters
- **Rules enabled:**

| Code | Rule set | Catches |
|---|---|---|
| `E`, `W` | pycodestyle | Style errors and warnings |
| `F` | pyflakes | Unused imports, undefined variables |
| `I` | isort | Import order |
| `B` | flake8-bugbear | Common bug patterns |
| `UP` | pyupgrade | Old syntax that has a modern replacement |
| `SIM` | flake8-simplify | Code that can be written more simply |

- **FastAPI exception:** bugbear normally warns about function calls in default arguments (`B008`). FastAPI uses `Depends()` and `Query()` this way on purpose, so they are marked as safe.
- **Excluded:** `alembic/versions/` — migration files are auto-generated by Alembic and are not edited by hand.

### Automatic check before each commit (optional)

`.pre-commit-config.yaml` runs Ruff on every commit, so badly formatted code never reaches the repository:

```bash
pre-commit install
```

After this, every `git commit` runs `ruff check --fix` and `ruff format` first. If they change anything, the commit stops so you can review the changes and commit again.

### Problems found and fixed when Ruff was added

| Problem | Count | Fix |
|---|---|---|
| Unsorted imports | 6 | Fixed automatically (`alembic/env.py` was also reordered by hand) |
| Missing newline at end of file | 5 | Fixed automatically |
| Line longer than 100 characters | 1 | Wrapped by the formatter |
| Imports not at the top of `alembic/env.py` | 4 | Kept on purpose, marked with `# noqa: E402` |
| "Unused" `import models` in `alembic/env.py` | 1 | Kept on purpose, marked with `# noqa: F401` |

The last two are a good example of why lint warnings need a human check. In `alembic/env.py`, the project folder must be added to `sys.path` **before** importing `database` and `models`, so those imports cannot be at the top. And `import models` looks unused, but importing it is what registers the tables on `Base.metadata`; without it, Alembic would see no tables. Running `--fix` blindly would have deleted that line.

---

## Architecture

The API is a **monolith**: one FastAPI application, one PostgreSQL database, one Redis cache, one Docker image and one deployment.

[`docs/monolith-vs-microservices.md`](docs/monolith-vs-microservices.md) compares monolithic and microservice architectures (structure, security, scalability, cost, testing, deployment and real-world experiences) and explains the decision:

- A monolith fits the current size: one team, a small and well-understood domain, and load tests with no errors at 100 concurrent users.
- The next step is a **modular monolith** (separate `auth` and `expenses` packages with clear interfaces).
- A part becomes a separate service only when it has clearly different scaling, release or team needs.

---

## Known Limitations

Known limitations and planned next steps:

- **Migrations run when the container starts.** This is simple and fine for one instance. With several instances, migrations should run once as a separate step.
- **No refresh token reuse detection.** Rotation gives a new refresh token on every refresh, but an older refresh token stays valid until it expires or the user logs out. Detecting reuse needs a stored ID for every refresh token.
- **No rate limiting.** Login and register are slow on purpose (bcrypt) and should be rate-limited before a public launch.
- **No pagination.** `GET /expenses` returns all of the user's expenses at once.
- **Validation field messages are English only.** The top-level message is translated, but the per-field messages come from Pydantic.

---

## License

This project is licensed under the [MIT License](LICENSE).
