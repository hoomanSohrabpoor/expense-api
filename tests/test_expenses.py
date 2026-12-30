import pytest

EXPENSE = {"description": "lunch", "amount": 25.5, "category": "food"}


def create_expense(client, **overrides):
    response = client.post("/expenses", json={**EXPENSE, **overrides})
    assert response.status_code == 201
    return response.json()


# --- Error cases: the custom exception is raised and handled ---


def test_get_missing_expense_returns_404_with_structured_error(user_client):
    response = user_client.get("/expenses/999")

    assert response.status_code == 404
    assert response.json() == {
        "status": 404,
        "code": "expense_not_found",
        "message": "Expense not found",
        "details": {"expense_id": 999},
    }


def test_delete_missing_expense_returns_error_message(user_client):
    response = user_client.delete("/expenses/999")

    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "expense_not_found"
    assert body["message"] == "Expense not found"
    assert body["details"] == {"expense_id": 999}


def test_update_missing_expense_returns_404(user_client):
    response = user_client.put("/expenses/999", json=EXPENSE)

    assert response.status_code == 404
    assert response.json()["code"] == "expense_not_found"


def test_deleted_expense_is_not_found_afterwards(user_client):
    expense = create_expense(user_client)
    assert user_client.delete(f"/expenses/{expense['id']}").status_code == 200

    response = user_client.get(f"/expenses/{expense['id']}")

    assert response.status_code == 404


def test_error_message_is_translated_with_query_parameter(user_client):
    response = user_client.get("/expenses/999?lang=fa")

    assert response.status_code == 404
    assert response.json()["message"] == "هزینه پیدا نشد"


def test_error_message_follows_accept_language_header(user_client):
    response = user_client.get("/expenses/999", headers={"Accept-Language": "fa-IR,fa;q=0.9"})

    assert response.json()["message"] == "هزینه پیدا نشد"


def test_error_code_is_the_same_in_every_language(user_client):
    english = user_client.get("/expenses/999?lang=en").json()
    persian = user_client.get("/expenses/999?lang=fa").json()

    assert english["code"] == persian["code"] == "expense_not_found"
    assert english["message"] != persian["message"]


# --- Login is required ---


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("get", "/expenses"),
        ("post", "/expenses"),
        ("get", "/expenses/1"),
        ("put", "/expenses/1"),
        ("delete", "/expenses/1"),
    ],
)
def test_expense_endpoints_require_login(client, method, url):
    response = client.request(method, url, json=EXPENSE)

    assert response.status_code == 401
    assert response.json()["code"] == "not_authenticated"


def test_invalid_access_token_returns_401(client):
    response = client.get("/expenses", headers={"Cookie": "access_token=not-a-real-token"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_access_token"


def test_login_error_is_translated(client):
    response = client.get("/expenses?lang=fa")

    assert response.json()["message"] == "وارد حساب کاربری نشده‌اید"


# --- Every user sees only their own expenses ---


def test_list_shows_only_your_own_expenses(user_client, other_client):
    mine = create_expense(user_client)
    create_expense(other_client, description="taxi")

    assert user_client.get("/expenses").json() == [mine]


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_another_users_expense_looks_missing(user_client, other_client, method):
    expense = create_expense(user_client)

    response = other_client.request(method, f"/expenses/{expense['id']}", json=EXPENSE)

    assert response.status_code == 404
    assert response.json()["code"] == "expense_not_found"
    # ...and the expense is unchanged for its owner.
    assert user_client.get(f"/expenses/{expense['id']}").json() == expense


# --- Success cases: the exception is NOT triggered on valid requests ---


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Expense API"}


def test_create_expense(user_client):
    response = user_client.post("/expenses", json=EXPENSE)

    assert response.status_code == 201
    assert response.json() == {"id": 1, **EXPENSE}


def test_get_existing_expense(user_client):
    expense = create_expense(user_client)

    response = user_client.get(f"/expenses/{expense['id']}")

    assert response.status_code == 200
    assert response.json() == expense


def test_list_expenses(user_client):
    first = create_expense(user_client)
    second = create_expense(user_client, description="taxi", amount=10)

    response = user_client.get("/expenses")

    assert response.status_code == 200
    assert response.json() == [first, second]


def test_update_existing_expense(user_client):
    expense = create_expense(user_client)
    changes = {"description": "dinner", "amount": 40.0, "category": "food"}

    response = user_client.put(f"/expenses/{expense['id']}", json=changes)

    assert response.status_code == 200
    assert response.json() == {"id": expense["id"], **changes}


def test_delete_existing_expense(user_client):
    expense = create_expense(user_client)

    response = user_client.delete(f"/expenses/{expense['id']}")

    assert response.status_code == 200
    assert response.json() == {"detail": "Expense deleted successfully"}


# --- Validation errors use the same structured format ---


def test_invalid_input_returns_structured_422(user_client):
    response = user_client.post("/expenses", json={**EXPENSE, "amount": -5})

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == 422
    assert body["code"] == "validation_error"
    assert body["message"] == "Invalid request data"
    assert [error["field"] for error in body["details"]["errors"]] == ["amount"]


def test_every_invalid_field_is_reported(user_client):
    response = user_client.post("/expenses", json={"description": "", "amount": 0})

    fields = {error["field"] for error in response.json()["details"]["errors"]}
    assert fields == {"description", "amount", "category"}


def test_validation_error_message_is_translated(user_client):
    response = user_client.post("/expenses?lang=fa", json={**EXPENSE, "category": "food123"})

    assert response.json()["message"] == "داده‌های درخواست نامعتبر است"
