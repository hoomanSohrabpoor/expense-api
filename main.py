from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from cache import Cache, expense_key, expense_list_key, get_cache
from config import ALLOWED_HOSTS, validate_settings
from database import SessionLocal
from exceptions import (
    AppError,
    ExpenseNotFoundError,
    InvalidAccessTokenError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    InvalidRequestError,
    NotAuthenticatedError,
    RefreshTokenMissingError,
    UsernameTakenError,
)
from i18n import get_language, get_translator, translations
from models import Category, Expense, User
from monitoring import init_sentry
from security import add_security_headers

validate_settings()
init_sentry()

app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
app.middleware("http")(add_security_headers)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """Turn any AppError into one consistent, translated JSON response."""
    language = get_language(request, request.query_params.get("lang"))
    _ = translations[language].gettext
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": exc.status_code,
            "code": exc.code,
            "message": _(exc.message),
            "details": exc.details,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return validation errors (422) in the same structured format as every other error."""
    errors = [
        {
            # ("body", "amount") -> "amount"; ("query", "lang") -> "lang"
            "field": ".".join(str(part) for part in error["loc"][1:]) or str(error["loc"][0]),
            "message": error["msg"],
        }
        for error in exc.errors()
    ]
    return await app_error_handler(request, InvalidRequestError(errors=errors))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def user_from_token(db: Session, token: str | None, token_type: str) -> User | None:
    """Return the user a token belongs to, or None if the token is missing or not valid.

    A token is valid only if its signature and expiry are correct, it has the expected
    type, and its version matches the user's current token_version (see logout).
    """
    payload = decode_token(token) if token else None
    if not payload or payload.get("type") != token_type:
        return None
    user = db.query(User).filter(User.username == payload.get("sub")).first()
    if user is None or payload.get("ver") != user.token_version:
        return None
    return user


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """FastAPI dependency for protected endpoints: the logged-in user, or a 401 error."""
    token = request.cookies.get("access_token")
    if not token:
        raise NotAuthenticatedError()
    user = user_from_token(db, token, "access")
    if user is None:
        raise InvalidAccessTokenError()
    return user


@app.get("/")
def home(_=Depends(get_translator)):
    return {"message": _("Welcome to the Expense API")}


@app.get("/health")
def health(db: Session = Depends(get_db), cache: Cache = Depends(get_cache)):
    """Report whether the database and the cache are reachable."""
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "unavailable"
    return {
        "status": "ok" if database == "ok" else "degraded",
        "database": database,
        "cache": cache.status(),
    }


class ExpenseIn(BaseModel):
    description: str = Field(min_length=1, max_length=100)
    amount: float = Field(gt=0)
    category: str = Field(pattern=r"^[a-zA-Z]+$")


class ExpenseOut(BaseModel):
    id: int
    description: str
    amount: float
    category: str


class UserRegister(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


def expense_to_dict(expense: Expense) -> dict:
    return {
        "id": expense.id,
        "description": expense.description,
        "amount": expense.amount,
        "category": expense.category.name,
    }


def get_or_create_category(db: Session, name: str) -> Category:
    category = db.query(Category).filter(Category.name == name).first()
    if category is None:
        category = Category(name=name)
        db.add(category)
    return category


def find_expense(db: Session, expense_id: int, user: User) -> Expense:
    """Return the user's expense.

    Another user's expense is reported as not found, so the API does not reveal
    which expense IDs exist.
    """
    expense = db.get(Expense, expense_id)
    if expense is None or expense.user_id != user.id:
        raise ExpenseNotFoundError(expense_id)
    return expense


@app.post("/expenses", status_code=201, response_model=ExpenseOut)
def create_expense(
    data: ExpenseIn,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
    user: User = Depends(get_current_user),
):
    expense = Expense(
        description=data.description,
        amount=data.amount,
        category=get_or_create_category(db, data.category),
        user=user,
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    cache.delete(expense_list_key(user.id))
    return expense_to_dict(expense)


@app.get("/expenses", response_model=list[ExpenseOut])
def get_all_expenses(
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
    user: User = Depends(get_current_user),
):
    cached = cache.get(expense_list_key(user.id))
    if cached is not None:
        return cached

    expenses = db.query(Expense).filter(Expense.user_id == user.id).order_by(Expense.id)
    result = [expense_to_dict(e) for e in expenses]
    cache.set(expense_list_key(user.id), result)
    return result


@app.get("/expenses/{expense_id}", response_model=ExpenseOut)
def get_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
    user: User = Depends(get_current_user),
):
    cached = cache.get(expense_key(user.id, expense_id))
    if cached is not None:
        return cached

    result = expense_to_dict(find_expense(db, expense_id, user))
    cache.set(expense_key(user.id, expense_id), result)
    return result


@app.put("/expenses/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: int,
    data: ExpenseIn,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
    user: User = Depends(get_current_user),
):
    expense = find_expense(db, expense_id, user)
    expense.description = data.description
    expense.amount = data.amount
    expense.category = get_or_create_category(db, data.category)
    db.commit()
    db.refresh(expense)
    cache.delete(expense_list_key(user.id), expense_key(user.id, expense_id))
    return expense_to_dict(expense)


@app.delete("/expenses/{expense_id}")
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
    user: User = Depends(get_current_user),
    _=Depends(get_translator),
):
    expense = find_expense(db, expense_id, user)
    db.delete(expense)
    db.commit()
    cache.delete(expense_list_key(user.id), expense_key(user.id, expense_id))
    return {"detail": _("Expense deleted successfully")}


@app.post("/register", status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == data.username).first()
    if existing:
        raise UsernameTakenError(username=data.username)

    user = User(
        name=data.name,
        username=data.username,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username}


def set_auth_cookies(response: Response, user: User) -> None:
    """Send a new access token and a new refresh token as HttpOnly cookies."""
    response.set_cookie(
        key="access_token",
        value=create_access_token(user.username, user.token_version),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=create_refresh_token(user.username, user.token_version),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/refresh",
    )


@app.post("/login")
def login(
    data: UserLogin, response: Response, db: Session = Depends(get_db), _=Depends(get_translator)
):
    user = db.query(User).filter(User.username == data.username).first()

    if not user or not verify_password(data.password, user.hashed_password):
        raise InvalidCredentialsError()

    set_auth_cookies(response, user)
    return {"detail": _("Login successful")}


@app.post("/refresh")
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _=Depends(get_translator),
):
    token = request.cookies.get("refresh_token")
    if not token:
        raise RefreshTokenMissingError()

    user = user_from_token(db, token, "refresh")
    if user is None:
        raise InvalidRefreshTokenError()

    # Rotation: the refresh token is replaced too, not only the access token.
    set_auth_cookies(response, user)
    return {"detail": _("Access token refreshed")}


@app.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _=Depends(get_translator),
):
    # Revoke every token issued so far, on every device, by moving to a new version.
    user = user_from_token(db, request.cookies.get("access_token"), "access")
    if user is not None:
        user.token_version += 1
        db.commit()

    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token", path="/refresh")
    return {"detail": _("Logout successful")}
