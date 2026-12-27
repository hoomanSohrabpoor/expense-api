EXPENSE = {"description": "lunch", "amount": 25.5, "category": "food"}


def create_expense(client, **overrides):
    response = client.post("/expenses", json={**EXPENSE, **overrides})
    assert response.status_code == 201
    return response.json()


# --- Error cases: the custom exception is raised and handled ---


def test_get_missing_expense_returns_404_with_structured_error(client):
    response = client.get("/expenses/999")

    assert response.status_code == 404
    assert response.json() == {
        "status": 404,
        "code": "expense_not_found",
        "message": "Expense not found",
        "details": {"expense_id": 999},
    }


def test_delete_missing_expense_returns_error_message(client):
    response = client.delete("/expenses/999")

    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "expense_not_found"
    assert body["message"] == "Expense not found"
    assert body["details"] == {"expense_id": 999}


def test_update_missing_expense_returns_404(client):
    response = client.put("/expenses/999", json=EXPENSE)

    assert response.status_code == 404
    assert response.json()["code"] == "expense_not_found"


def test_deleted_expense_is_not_found_afterwards(client):
    expense = create_expense(client)
    assert client.delete(f"/expenses/{expense['id']}").status_code == 200

    response = client.get(f"/expenses/{expense['id']}")

    assert response.status_code == 404


def test_error_message_is_translated_with_query_parameter(client):
    response = client.get("/expenses/999?lang=fa")

    assert response.status_code == 404
    assert response.json()["message"] == "هزینه پیدا نشد"


def test_error_message_follows_accept_language_header(client):
    response = client.get("/expenses/999", headers={"Accept-Language": "fa-IR,fa;q=0.9"})

    assert response.json()["message"] == "هزینه پیدا نشد"


def test_error_code_is_the_same_in_every_language(client):
    english = client.get("/expenses/999?lang=en").json()
    persian = client.get("/expenses/999?lang=fa").json()

    assert english["code"] == persian["code"] == "expense_not_found"
    assert english["message"] != persian["message"]


# --- Success cases: the exception is NOT triggered on valid requests ---


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Expense API"}


def test_create_expense(client):
    response = client.post("/expenses", json=EXPENSE)

    assert response.status_code == 201
    assert response.json() == {"id": 1, **EXPENSE}


def test_get_existing_expense(client):
    expense = create_expense(client)

    response = client.get(f"/expenses/{expense['id']}")

    assert response.status_code == 200
    assert response.json() == expense


def test_list_expenses(client):
    first = create_expense(client)
    second = create_expense(client, description="taxi", amount=10)

    response = client.get("/expenses")

    assert response.status_code == 200
    assert response.json() == [first, second]


def test_update_existing_expense(client):
    expense = create_expense(client)
    changes = {"description": "dinner", "amount": 40.0, "category": "food"}

    response = client.put(f"/expenses/{expense['id']}", json=changes)

    assert response.status_code == 200
    assert response.json() == {"id": expense["id"], **changes}


def test_delete_existing_expense(client):
    expense = create_expense(client)

    response = client.delete(f"/expenses/{expense['id']}")

    assert response.status_code == 200
    assert response.json() == {"detail": "Expense deleted successfully"}


# --- Validation errors are not affected by the custom handler ---


def test_invalid_input_still_returns_422(client):
    response = client.post("/expenses", json={**EXPENSE, "amount": -5})

    assert response.status_code == 422
    assert "code" not in response.json()
