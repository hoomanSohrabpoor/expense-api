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

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()
