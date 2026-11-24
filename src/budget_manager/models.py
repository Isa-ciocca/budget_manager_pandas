ALLOWED_KINDS = {"expense", "income"}
ALLOWED_CATEGORIES = {"work", "school", "food", "gas", "rent", "shopping"}
DEFAULT_CURRENCY = "EUR"

def make_transaction(transaction_id, date, kind, category, amount, currency):
    return {
        "id": transaction_id,
        "date": date,
        "kind": kind,
        "category": category,
        "amount": amount,
        "currency": currency
    }