import pytest

from exceptions import AppError, ExpenseNotFoundError
from i18n import translations

ALL_ERRORS = AppError.__subclasses__()


def test_expense_not_found_error_carries_status_and_id():
    error = ExpenseNotFoundError(7)

    assert error.status_code == 404
    assert error.code == "expense_not_found"
    assert error.message == "Expense not found"
    assert error.expense_id == 7
    assert error.details == {"expense_id": 7}


def test_expense_not_found_error_can_be_raised_and_caught():
    with pytest.raises(AppError) as caught:
        raise ExpenseNotFoundError(3)

    assert caught.value.expense_id == 3


@pytest.mark.parametrize("error_class", ALL_ERRORS, ids=lambda cls: cls.__name__)
def test_every_error_is_a_client_or_auth_error(error_class):
    assert error_class.status_code in {400, 401, 404, 422}
    assert error_class.code != AppError.code


@pytest.mark.parametrize("error_class", ALL_ERRORS, ids=lambda cls: cls.__name__)
def test_every_error_message_has_a_persian_translation(error_class):
    translated = translations["fa"].gettext(error_class.message)

    assert translated != error_class.message, f"missing Persian translation for {error_class}"
