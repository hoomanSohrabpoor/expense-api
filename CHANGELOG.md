# Changelog

All notable changes to this project are listed here, newest first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Security policy (`SECURITY.md`) with private vulnerability reporting.
- Dependabot version updates for Python packages, GitHub Actions and the Docker base image, grouped into one pull request per month.
- CodeQL code scanning.

---

## [1.1.0] - 2026-12-30

Expenses now belong to users, and the authentication flow is complete.

### Added

- **Login required for expenses.** All `/expenses` endpoints use a `get_current_user` dependency and return `401` (`not_authenticated` or `invalid_access_token`) without a valid access token.
- **Per-user expenses.** Every expense has an owner; users only see and change their own expenses. Another user's expense returns `404`, so expense IDs are not revealed.
- **Refresh token rotation.** `/refresh` returns a new refresh token together with the new access token.
- **Real logout.** Every token carries the user's `token_version`; logout increases it, so all earlier tokens of that user stop working at once.
- **Structured validation errors.** Pydantic `422` errors use the same JSON format as every other error (`validation_error`), list every invalid field, and have a translated message.
- Migration `5b7e2f9a1c4d`: `users.token_version`, and `expenses.user_id` is required and indexed.
- MIT license.
- 25 new tests (88 in total), including access control between two users, token revocation, and rejecting tokens signed with another algorithm.

### Changed

- Cache keys include the user ID (`users:{user_id}:expenses`), so cached data is never shared between users.
- The CI smoke test and the load tests register and log in before using expense endpoints.
- Code comments are in English everywhere.

### Removed

- Expenses without an owner (created before login was required) are deleted by the migration, because no user could reach them.

### Security

- Replaced `python-jose` with `PyJWT`. `python-jose` has a critical advisory (GHSA-3qf3-8w2g-rqmx) with no patched version. The app was not affected, because it signs tokens with a secret key (HS256) and only accepts that algorithm, but the dependency is now gone.
- The default development `SECRET_KEY` is now at least 32 bytes, the minimum recommended for HS256.

---

## [1.0.0] - 2026-12-28

First complete release: the API with database, authentication, translations, caching, tests, Docker, production setup and a CI/CD pipeline.

### Added

- **Architecture decision record** comparing monolithic and microservice architectures, and why this project stays a monolith for now (`docs/monolith-vs-microservices.md`).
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
