# Changelog

All notable changes to this project are listed here, newest first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## Course exercises

Each exercise was done in its own branch. A tag marks the exact state of each branch when the exercise was finished, so it stays unchanged even if the branch moves later.

| # | Exercise | Branch | Tag | In `master` |
|---|---|---|---|---|
| 1 | CRUD API | `master` | — | Yes |
| 2 | Validation with Pydantic | `master` | — | Yes |
| 3 | Database design, SQLAlchemy, Alembic | `master` | — | Yes |
| 4 | JWT authentication | `feature/auth` | `exercise/auth` | Yes |
| 5 | Multi-language support | `feature/i18n` | `exercise/i18n` | Yes |
| 6 | Lint and reformat | `feature/lint` | `exercise/lint` | Yes |
| 7 | Error handling and tests | `feature/error-handling` | `exercise/error-handling` | Yes |
| 8 | Dockerization | `feature/docker` | `exercise/docker` | Yes |
| 9 | Load testing | `feature/loadtest` | `exercise/loadtest` | Yes |
| 10 | Production deployment | `feature/production` | `exercise/production` | Yes |
| 11 | CI/CD | `feature/ci-cd` | `exercise/ci-cd` | Yes |
| 12 | Monolith vs microservices research | `feature/architecture-doc` | `exercise/architecture-doc` | Not yet |

---

## [1.0.0] - 2026-12-28

First complete release: the API with database, authentication, translations, caching, tests, Docker, production setup and a CI/CD pipeline.

### Added

- **CI/CD pipeline** (GitHub Actions): lint, tests, Docker build with a full-stack smoke test against PostgreSQL and Redis, and deployment to Render from `master` through a deploy hook.
- **Multi-stage Dockerfile**, and a research document comparing single-stage and multi-stage builds with measured image sizes (`docs/dockerfile-multi-stage.md`).
- **Production setup**: `entrypoint.sh` (wait for the database, run migrations, start Uvicorn with workers), Sentry monitoring without personal data, security headers and HSTS, a startup check that refuses a weak `SECRET_KEY`, and a Render Blueprint (`render.yaml`).
- **Load tests** with Locust: normal and stress scenarios, with recorded results and findings (`loadtest/RESULTS.md`).

### Changed

- Render auto-deploy is off; only the CI/CD pipeline releases new versions, after every check has passed.
- Hosting-provider database URLs (`postgres://`, `postgresql://`) are converted automatically to the `psycopg` driver.

### Fixed

- The entrypoint could not import project modules when running `scripts/wait_for_db.py` by path; it now runs as a module.
- The first multi-stage image was 3 MB bigger than the single-stage one because pip was copied twice; the virtual environment is now created without pip.

---

## [0.5.0] - 2026-12-20

### Added

- Docker setup: `Dockerfile`, `docker-compose.yml` with the API, PostgreSQL and Redis, `.dockerignore` and `.env.example`.
- Settings read from environment variables (`config.py`).
- Expenses stored in the database instead of an in-memory dictionary.
- Optional Redis cache for expense reads, cleared on every write; the app keeps working when Redis is down.
- `GET /health` endpoint for the database and the cache.

## [0.4.0] - 2026-12-01

### Added

- Custom exception classes and one exception handler that returns every error as structured JSON (`status`, `code`, `message`, `details`).
- Test suite with pytest and TestClient, using an in-memory database for every test.
- Ruff for linting and formatting, with a pre-commit hook.

## [0.3.0] - 2026-11-08

### Added

- English and Persian responses with gettext (`.po` / `.mo` files), chosen by the `?lang=` parameter or the `Accept-Language` header.

## [0.2.0] - 2026-10-21

### Added

- JWT authentication with access and refresh tokens stored in HttpOnly cookies: register, login, refresh and logout endpoints.
- Password hashing with bcrypt.

## [0.1.0] - 2026-09-04

### Added

- CRUD endpoints for expenses.
- Input and output validation with Pydantic, including a regex for categories.
- Relational database design (users, categories, expenses) with SQLAlchemy, Alembic migrations, and a schema diagram.
