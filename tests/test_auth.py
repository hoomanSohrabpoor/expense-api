from datetime import datetime, timedelta, timezone

import jwt
import pytest

from auth import create_access_token, create_refresh_token
from config import SECRET_KEY

USER = {"name": "Ali", "username": "ali", "password": "secret123"}


def register(client):
    response = client.post("/register", json=USER)
    assert response.status_code == 201
    return response.json()


# --- Error cases ---


def test_register_duplicate_username_returns_400(client):
    register(client)

    response = client.post("/register", json=USER)

    assert response.status_code == 400
    assert response.json() == {
        "status": 400,
        "code": "username_taken",
        "message": "Username already taken",
        "details": {"username": "ali"},
    }


def test_login_with_wrong_password_returns_401(client):
    register(client)

    response = client.post("/login", json={"username": "ali", "password": "wrong-pass"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_credentials"


def test_login_error_does_not_reveal_whether_the_user_exists(client):
    register(client)

    wrong_password = client.post("/login", json={"username": "ali", "password": "wrong-pass"})
    unknown_user = client.post("/login", json={"username": "nobody", "password": "wrong-pass"})

    assert wrong_password.json() == unknown_user.json()


def test_refresh_without_cookie_returns_401(client):
    response = client.post("/refresh")

    assert response.status_code == 401
    assert response.json()["code"] == "refresh_token_missing"


def test_refresh_with_invalid_token_returns_401(client):
    response = client.post("/refresh", headers={"Cookie": "refresh_token=not-a-real-token"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_refresh_token"


def test_refresh_rejects_an_access_token(client):
    access_token = create_access_token("ali")

    response = client.post("/refresh", headers={"Cookie": f"refresh_token={access_token}"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_refresh_token"


# The forged HS512 token uses the app's key, which is shorter than HS512 recommends.
@pytest.mark.filterwarnings("ignore::jwt.warnings.InsecureKeyLengthWarning")
def test_refresh_rejects_a_token_signed_with_another_algorithm(client):
    expire = datetime.now(timezone.utc) + timedelta(minutes=5)
    payload = {"sub": "ali", "exp": expire, "type": "refresh"}
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS512")

    response = client.post("/refresh", headers={"Cookie": f"refresh_token={token}"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_refresh_token"


def test_auth_error_is_translated(client):
    response = client.post("/refresh?lang=fa")

    assert response.json()["message"] == "توکن تمدید ارسال نشده است"


# --- Success cases ---


def test_register_success(client):
    response = client.post("/register", json=USER)

    assert response.status_code == 201
    assert response.json() == {"id": 1, "username": "ali"}


def test_login_success_sets_both_cookies(client):
    register(client)

    response = client.post("/login", json={"username": "ali", "password": "secret123"})

    assert response.status_code == 200
    assert response.json() == {"detail": "Login successful"}
    cookies = " ".join(response.headers.get_list("set-cookie"))
    assert "access_token=" in cookies
    assert "refresh_token=" in cookies
    assert "HttpOnly" in cookies


def test_refresh_success(client):
    register(client)
    refresh_token = create_refresh_token("ali")

    response = client.post("/refresh", headers={"Cookie": f"refresh_token={refresh_token}"})

    assert response.status_code == 200
    assert response.json() == {"detail": "Access token refreshed"}


def test_logout(client):
    response = client.post("/logout")

    assert response.status_code == 200
    assert response.json() == {"detail": "Logout successful"}


def test_refresh_replaces_both_tokens(user_client):
    response = user_client.post("/refresh")

    assert response.status_code == 200
    cookies = " ".join(response.headers.get_list("set-cookie"))
    assert "access_token=" in cookies
    assert "refresh_token=" in cookies


# --- Logout revokes tokens ---


def test_logout_revokes_the_old_access_token(user_client):
    old_access_token = user_client.cookies.get("access_token")
    assert old_access_token
    user_client.post("/logout")

    response = user_client.get("/expenses", headers={"Cookie": f"access_token={old_access_token}"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_access_token"


def test_logout_revokes_the_old_refresh_token(user_client):
    old_refresh_token = user_client.cookies.get("refresh_token")
    assert old_refresh_token
    user_client.post("/logout")

    response = user_client.post(
        "/refresh", headers={"Cookie": f"refresh_token={old_refresh_token}"}
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_refresh_token"


def test_login_after_logout_works_again(user_client):
    user_client.post("/logout")

    user_client.post("/login", json={"username": "ali", "password": "secret123"})

    assert user_client.get("/expenses").status_code == 200


def test_refresh_token_of_an_unknown_user_is_rejected(client):
    token = create_refresh_token("ghost")

    response = client.post("/refresh", headers={"Cookie": f"refresh_token={token}"})

    assert response.status_code == 401
