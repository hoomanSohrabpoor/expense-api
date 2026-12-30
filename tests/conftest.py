import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
from cache import Cache, get_cache
from database import Base


class FakeRedis:
    """A tiny in-memory stand-in for a Redis client, so tests need no Redis server."""

    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def setex(self, key, ttl, value):
        self.store[key] = value

    def delete(self, *keys):
        for key in keys:
            self.store.pop(key, None)

    def ping(self):
        return True


@pytest.fixture
def db_session_factory():
    """A fresh in-memory SQLite database for each test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, autocommit=False)
    engine.dispose()


@pytest.fixture
def cache():
    """The cache used by the app during a test. Disabled by default."""
    return Cache(None, ttl_seconds=60)


@pytest.fixture
def client(db_session_factory, cache):
    """A test client with a clean database and its own cache.

    Every test gets its own clean state, so tests never affect each other
    and never touch the real expenses.db file or a real Redis server.
    """

    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[main.get_db] = override_get_db
    main.app.dependency_overrides[get_cache] = lambda: cache

    # https, so the client stores and sends back the Secure auth cookies like a browser.
    with TestClient(main.app, base_url="https://testserver") as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def log_in(client, username, password="secret123"):
    """Register a user and log in. The client keeps the auth cookies."""
    client.post(
        "/register", json={"name": username.title(), "username": username, "password": password}
    )
    response = client.post("/login", json={"username": username, "password": password})
    assert response.status_code == 200


@pytest.fixture
def user_client(client):
    """The test client, logged in as the user "ali" (user ID 1)."""
    log_in(client, "ali")
    return client


@pytest.fixture
def other_client(user_client):
    """A second client on the same database, logged in as another user, "sara"."""
    with TestClient(main.app, base_url="https://testserver") as other:
        log_in(other, "sara")
        yield other
