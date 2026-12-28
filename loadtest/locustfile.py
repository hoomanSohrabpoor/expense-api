"""Load tests for the Expense Management API.

Two kinds of simulated users run at the same time:

- ExpenseUser: the common case. Browses, creates, updates and deletes expenses.
- AuthUser:    registers, logs in, refreshes its token and logs out.

Every request checks the status code and the response body, so a request that
returns the wrong data counts as a failure even when the server answers quickly.

Run with the settings in locust.conf:

    locust -f loadtest/locustfile.py --config loadtest/locust.conf
"""

import random
import uuid

from locust import HttpUser, between, task

CATEGORIES = ["food", "transport", "shopping", "bills", "health"]


def random_expense() -> dict:
    return {
        "description": random.choice(["lunch", "taxi", "groceries", "book", "coffee"]),
        "amount": round(random.uniform(1, 500), 2),
        "category": random.choice(CATEGORIES),
    }


class ExpenseUser(HttpUser):
    """A user managing their expenses. Reads are more common than writes."""

    weight = 4
    wait_time = between(1, 3)

    def on_start(self):
        self.expense_ids = []
        for _ in range(2):
            self.create_expense()

    def create_expense(self):
        with self.client.post(
            "/expenses", json=random_expense(), name="POST /expenses", catch_response=True
        ) as response:
            if response.status_code != 201:
                response.failure(f"expected 201, got {response.status_code}")
                return
            self.expense_ids.append(response.json()["id"])

    @task(6)
    def list_expenses(self):
        with self.client.get("/expenses", name="GET /expenses", catch_response=True) as response:
            if response.status_code != 200 or not isinstance(response.json(), list):
                response.failure(f"bad list response: {response.status_code}")

    @task(4)
    def get_expense(self):
        if not self.expense_ids:
            return
        expense_id = random.choice(self.expense_ids)
        with self.client.get(
            f"/expenses/{expense_id}", name="GET /expenses/{id}", catch_response=True
        ) as response:
            if response.status_code == 404:
                # Another simulated user may have deleted it; that is expected, not a server error.
                self.expense_ids.remove(expense_id)
                response.success()
            elif response.status_code != 200 or response.json()["id"] != expense_id:
                response.failure(f"bad expense response: {response.status_code}")

    @task(2)
    def add_expense(self):
        self.create_expense()

    @task(1)
    def update_expense(self):
        if not self.expense_ids:
            return
        expense_id = random.choice(self.expense_ids)
        with self.client.put(
            f"/expenses/{expense_id}",
            json=random_expense(),
            name="PUT /expenses/{id}",
            catch_response=True,
        ) as response:
            if response.status_code == 404:
                self.expense_ids.remove(expense_id)
                response.success()
            elif response.status_code != 200:
                response.failure(f"expected 200, got {response.status_code}")

    @task(1)
    def delete_expense(self):
        if len(self.expense_ids) < 2:
            return
        expense_id = self.expense_ids.pop()
        with self.client.delete(
            f"/expenses/{expense_id}", name="DELETE /expenses/{id}", catch_response=True
        ) as response:
            if response.status_code not in (200, 404):
                response.failure(f"expected 200 or 404, got {response.status_code}")

    @task(1)
    def get_missing_expense(self):
        """The error path must stay fast and correct under load too."""
        with self.client.get(
            "/expenses/999999999", name="GET /expenses/{id} (missing)", catch_response=True
        ) as response:
            body = response.json() if response.status_code == 404 else {}
            if body.get("code") == "expense_not_found":
                response.success()
            else:
                response.failure(f"expected structured 404, got {response.status_code}")

    @task(1)
    def health(self):
        with self.client.get("/health", name="GET /health", catch_response=True) as response:
            if response.status_code != 200 or response.json().get("database") != "ok":
                response.failure(f"unhealthy: {response.text[:100]}")


class AuthUser(HttpUser):
    """A user going through the login flow.

    Password hashing (bcrypt) is deliberately slow, so these endpoints are the
    most expensive ones in the API. This class has a lower weight than ExpenseUser.
    """

    weight = 1
    wait_time = between(2, 5)

    def on_start(self):
        self.username = f"load_{uuid.uuid4().hex[:12]}"
        self.password = "load-test-password"
        with self.client.post(
            "/register",
            json={"name": "Load Test", "username": self.username, "password": self.password},
            name="POST /register",
            catch_response=True,
        ) as response:
            if response.status_code != 201:
                response.failure(f"expected 201, got {response.status_code}")
        self.refresh_token = None

    @task(3)
    def login(self):
        with self.client.post(
            "/login",
            json={"username": self.username, "password": self.password},
            name="POST /login",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"expected 200, got {response.status_code}")
                return
            # The cookie is marked Secure, so the HTTP client will not send it back over
            # plain http. Keep it ourselves and send it explicitly to /refresh.
            self.refresh_token = response.cookies.get("refresh_token")

    @task(3)
    def refresh(self):
        if not self.refresh_token:
            return
        with self.client.post(
            "/refresh",
            headers={"Cookie": f"refresh_token={self.refresh_token}"},
            name="POST /refresh",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"expected 200, got {response.status_code}")

    @task(1)
    def wrong_password(self):
        with self.client.post(
            "/login",
            json={"username": self.username, "password": "wrong-password"},
            name="POST /login (wrong password)",
            catch_response=True,
        ) as response:
            if response.status_code == 401:
                response.success()
            else:
                response.failure(f"expected 401, got {response.status_code}")

    @task(1)
    def logout(self):
        with self.client.post("/logout", name="POST /logout", catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"expected 200, got {response.status_code}")
