from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from config import SECRET_KEY

# --- Settings ---
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15  # short-lived
REFRESH_TOKEN_EXPIRE_DAYS = 7  # long-lived

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# --- Password hashing ---
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# --- Creating tokens ---
def _create_token(username: str, version: int, token_type: str, lifetime: timedelta) -> str:
    payload = {
        "sub": username,
        "ver": version,
        "type": token_type,
        "exp": datetime.now(timezone.utc) + lifetime,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(username: str, version: int = 0) -> str:
    return _create_token(
        username, version, "access", timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )


def create_refresh_token(username: str, version: int = 0) -> str:
    return _create_token(username, version, "refresh", timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))


# --- Checking tokens ---
def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        return None
