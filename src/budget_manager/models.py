ALLOWED_KINDS = {"expense", "income"}
ALLOWED_CATEGORIES = {"work", "school", "food", "gas", "rent", "shopping"}
ALLOWED_CURRENCIES = {"EUR", "USD", "GBP"}
DEFAULT_CURRENCY = "EUR"
MAX_AMOUNT = 1000000000
REQUIRED_COLUMNS = ["id", "date", "kind", "category", "amount", "currency"]

def make_transaction(transaction_id, date, kind, category, amount, currency):
    return {
        "id": transaction_id,
        "date": date,
        "kind": kind,
        "category": category,
        "amount": amount,
        "currency": currency
    }