import math
from datetime import datetime

from budget_manager.models import ALLOWED_KINDS, ALLOWED_CATEGORIES, ALLOWED_CURRENCIES, MAX_AMOUNT


def validate_id(transaction_id):
    if transaction_id == "":
        raise ValueError("id must not be empty")
    if " " in transaction_id:
        raise ValueError(f"id must not contain spaces, got '{transaction_id}'")
    return transaction_id


def validate_kind(kind):
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"kind must be 'expense' or 'income', got '{kind}'")
    return kind


def validate_category(category):
    if category not in ALLOWED_CATEGORIES:
        raise ValueError(f"category '{category}' is not allowed")
    return category


def validate_amount(amount):
    try:
        number = float(amount)
    except ValueError as error:
        raise ValueError(f"amount must be a number, got '{amount}'") from error
    if not math.isfinite(number):
        raise ValueError(f"amount must be a finite number, got '{amount}'")
    if number <= 0:
        raise ValueError(f"amount must be greater than 0, got {number}")
    if number > MAX_AMOUNT:
        raise ValueError(f"amount must be at most {MAX_AMOUNT}, got {number}")
    return number


def validate_date(date):
    error_message = f"date must be a real calendar date as YYYY-MM-DD, got '{date}'"
    if len(date) != 10:
        raise ValueError(error_message)
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError as error:
        raise ValueError(error_message) from error
    return date


def validate_currency(currency):
    if currency not in ALLOWED_CURRENCIES:
        allowed = ", ".join(sorted(ALLOWED_CURRENCIES))
        raise ValueError(f"currency must be one of {allowed}, got '{currency}'")
    return currency


def validate_month(month):
    error_message = f"month must look like YYYY-MM, got '{month}'"
    if len(month) != 7:
        raise ValueError(error_message)
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError as error:
        raise ValueError(error_message) from error
    return month


VALIDATORS = {
    "id": validate_id,
    "date": validate_date,
    "kind": validate_kind,
    "category": validate_category,
    "amount": validate_amount,
    "currency": validate_currency,
}