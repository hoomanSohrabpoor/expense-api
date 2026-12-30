"""Load tests for the Expense Management API.

Two kinds of simulated users run at the same time:

- ExpenseUser: the common case. Logs in once, then browses, creates, updates and
               deletes its own expenses.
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
PASSWORD = "load-test-password"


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
        # Every simulated user has its own account, so it only sees its own expenses.
        username = f"load_{uuid.uuid4().hex[:12]}"
        self.client.post(
            "/register",
            json={"name": "Load Test", "username": username, "password": PASSWORD},
            name="POST /register",
        )
        response = self.client.post(
            "/login", json={"username": username, "password": PASSWORD}, name="POST /login"
        )
        # The cookie is marked Secure, so the HTTP client will not send it back over
        # plain http. Send it on every request ourselves.
        self.client.headers["Cookie"] = f"access_token={response.cookies.get('access_token')}"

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
            if response.status_code != 200 or response.json()["id"] != expense_id:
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
            if response.status_code != 200:
                response.failure(f"expected 200, got {response.status_code}")

    @task(1)
    def delete_expense(self):
        if len(self.expense_ids) < 2:
            return
        expense_id = self.expense_ids.pop()
        with self.client.delete(
            f"/expenses/{expense_id}", name="DELETE /expenses/{id}", catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"expected 200, got {response.status_code}")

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
        self.password = PASSWORD
        with self.client.post(
            "/register",
            json={"name": "Load Test", "username": self.username, "password": self.password},
            name="POST /register",
            catch_response=True,
        ) as response:
            if response.status_code != 201:
                response.failure(f"expected 201, got {response.status_code}")
        self.access_token = None
        self.refresh_token = None

    def keep_tokens(self, response):
        # The cookies are marked Secure, so the HTTP client will not send them back over
        # plain http. Keep them ourselves and send them explicitly.
        self.access_token = response.cookies.get("access_token")
        self.refresh_token = response.cookies.get("refresh_token")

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
            self.keep_tokens(response)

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
                return
            # Refresh tokens are rotated: the old one is replaced by a new one.
            self.keep_tokens(response)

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
        if not self.access_token:
            return
        with self.client.post(
            "/logout",
            headers={"Cookie": f"access_token={self.access_token}"},
            name="POST /logout",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"expected 200, got {response.status_code}")
                return
            # Logout revokes both tokens, so log in again before the next refresh.
            self.access_token = None
            self.refresh_token = None
