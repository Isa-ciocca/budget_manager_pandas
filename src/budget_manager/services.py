from budget_manager.models import make_transaction, DEFAULT_CURRENCY
from budget_manager.validation import (
    validate_amount,
    validate_category,
    validate_kind,
    validate_date,
    validate_currency,
)


def next_id(transactions):
    highest = 0
    for transaction in transactions:
        number = int(transaction["id"][1:]) 
        if number > highest:
            highest = number
    return f"T{highest + 1:03d}"


def add_transaction(transactions, amount, category, kind, date, currency=DEFAULT_CURRENCY):
    clean_amount = validate_amount(amount)
    clean_category = validate_category(category)
    clean_kind = validate_kind(kind)
    clean_date = validate_date(date)
    clean_currency = validate_currency(currency)
    transaction = make_transaction(
        next_id(transactions),
        clean_date,
        clean_kind,
        clean_category,
        clean_amount,
        clean_currency,
    )
    transactions.append(transaction)
    return transaction


def import_rows(transactions, rows):
    added = 0
    errors = []
    for row_number, row in enumerate(rows, start=1):
        try:
            add_transaction(
                transactions,
                (row.get("amount") or "").strip(),
                (row.get("category") or "").strip(),
                (row.get("kind") or "").strip(),
                (row.get("date") or "").strip(),
                (row.get("currency") or "").strip(),
            )
            added += 1
        except ValueError as error:
            errors.append(f"Row {row_number}: {error}")
    return added, errors


def summarize(transactions):
    total_income = 0
    total_expenses = 0
    for transaction in transactions:
        if transaction["kind"] == "income":
            total_income += transaction["amount"]
        else:
            total_expenses += transaction["amount"]
    return {
        "income": round(total_income, 2),
        "expenses": round(total_expenses, 2),
        "balance": round(total_income - total_expenses, 2),
    }