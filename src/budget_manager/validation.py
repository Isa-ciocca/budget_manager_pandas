from budget_manager.models import ALLOWED_KINDS, ALLOWED_CATEGORIES, DEFAULT_CURRENCY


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
    except ValueError:
        raise ValueError(f"amount must be a number, got '{amount}'")
    if number <= 0:
        raise ValueError(f"amount must be greater than 0, got {number}")
    return number

def validate_date(date):
    error_message = f"date must look like YYYY-MM-DD, got '{date}'"
    parts = date.split("-")
    if len(parts) != 3:
        raise ValueError(error_message)
    year, month, day = parts
    if not year.isdigit() or not month.isdigit() or not day.isdigit():
        raise ValueError(error_message)
    if int(month) < 1 or int(month) > 12:
        raise ValueError(f"month must be between 1 and 12, got {month}")
    if int(day) < 1 or int(day) > 31:
        raise ValueError(f"day must be between 1 and 31, got {day}")
    return date


def validate_currency(currency):
    if currency != DEFAULT_CURRENCY:
        raise ValueError(f"currency must be '{DEFAULT_CURRENCY}', got '{currency}'")
    return currency