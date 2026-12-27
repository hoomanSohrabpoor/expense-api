import pytest
import redis

from cache import ALL_EXPENSES_KEY, Cache, expense_key
from models import Expense
from tests.conftest import FakeRedis

EXPENSE = {"description": "lunch", "amount": 25.5, "category": "food"}


@pytest.fixture
def cache():
    """Replace the default disabled cache with a working in-memory one."""
    return Cache(FakeRedis(), ttl_seconds=60)


def change_amount_behind_the_cache(db_session_factory, expense_id, amount):
    """Edit the database directly, so only the cache still has the old value."""
    db = db_session_factory()
    db.get(Expense, expense_id).amount = amount
    db.commit()
    db.close()


# --- Reads are served from the cache ---


def test_list_is_stored_in_the_cache(client, cache):
    client.post("/expenses", json=EXPENSE)

    client.get("/expenses")

    assert cache.get(ALL_EXPENSES_KEY)[0]["description"] == "lunch"


def test_single_expense_is_served_from_the_cache(client, cache, db_session_factory):
    expense_id = client.post("/expenses", json=EXPENSE).json()["id"]
    client.get(f"/expenses/{expense_id}")  # fills the cache

    change_amount_behind_the_cache(db_session_factory, expense_id, 999)
    response = client.get(f"/expenses/{expense_id}")

    assert response.json()["amount"] == 25.5  # old value, so it came from the cache


# --- Writes clear the cache, so clients never see stale data ---


def test_create_clears_the_list_cache(client, cache):
    client.post("/expenses", json=EXPENSE)
    client.get("/expenses")

    client.post("/expenses", json={**EXPENSE, "description": "taxi"})

    assert cache.get(ALL_EXPENSES_KEY) is None
    assert len(client.get("/expenses").json()) == 2


def test_update_clears_the_cache(client, cache):
    expense_id = client.post("/expenses", json=EXPENSE).json()["id"]
    client.get(f"/expenses/{expense_id}")
    client.get("/expenses")

    client.put(f"/expenses/{expense_id}", json={**EXPENSE, "amount": 40})

    assert cache.get(expense_key(expense_id)) is None
    assert cache.get(ALL_EXPENSES_KEY) is None
    assert client.get(f"/expenses/{expense_id}").json()["amount"] == 40


def test_delete_clears_the_cache(client, cache):
    expense_id = client.post("/expenses", json=EXPENSE).json()["id"]
    client.get(f"/expenses/{expense_id}")

    client.delete(f"/expenses/{expense_id}")

    assert cache.get(expense_key(expense_id)) is None
    assert client.get(f"/expenses/{expense_id}").status_code == 404


# --- The app keeps working when Redis is down ---


class BrokenRedis:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise redis.ConnectionError("Redis is down")

        return fail


def test_app_works_when_redis_is_down(client, monkeypatch, cache):
    monkeypatch.setattr(cache, "client", BrokenRedis())

    created = client.post("/expenses", json=EXPENSE)
    listed = client.get("/expenses")

    assert created.status_code == 201
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_disabled_cache_does_nothing():
    cache = Cache(None, ttl_seconds=60)

    cache.set("key", {"a": 1})

    assert cache.get("key") is None
    assert cache.status() == "disabled"


def test_health_reports_cache_status(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "cache": "ok"}


def test_health_reports_unavailable_redis(client, monkeypatch, cache):
    monkeypatch.setattr(cache, "client", BrokenRedis())

    assert client.get("/health").json()["cache"] == "unavailable"
