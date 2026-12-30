"""Custom errors raised by the API.

Every error inherits from AppError. A single exception handler in main.py turns
any AppError into the same JSON shape, so clients always get a predictable response.
"""


class AppError(Exception):
    """Base class for all errors the API reports to the client.

    Subclasses set three class attributes:
    - status_code: the HTTP status code
    - code: a stable machine-readable error name (never translated)
    - message: the English message, also used as the translation key (msgid)
    """

    status_code: int = 500
    code: str = "internal_error"
    message: str = "Internal server error"

    def __init__(self, **details):
        super().__init__(self.message)
        self.details = details


class ExpenseNotFoundError(AppError):
    status_code = 404
    code = "expense_not_found"
    message = "Expense not found"

    def __init__(self, expense_id: int):
        super().__init__(expense_id=expense_id)
        self.expense_id = expense_id


class UsernameTakenError(AppError):
    status_code = 400
    code = "username_taken"
    message = "Username already taken"


class InvalidCredentialsError(AppError):
    status_code = 401
    code = "invalid_credentials"
    message = "Invalid username or password"


class RefreshTokenMissingError(AppError):
    status_code = 401
    code = "refresh_token_missing"
    message = "Refresh token missing"


class InvalidRefreshTokenError(AppError):
    status_code = 401
    code = "invalid_refresh_token"
    message = "Invalid or expired refresh token"


class NotAuthenticatedError(AppError):
    status_code = 401
    code = "not_authenticated"
    message = "Not authenticated"


class InvalidAccessTokenError(AppError):
    status_code = 401
    code = "invalid_access_token"
    message = "Invalid or expired access token"


class InvalidRequestError(AppError):
    status_code = 422
    code = "validation_error"
    message = "Invalid request data"
