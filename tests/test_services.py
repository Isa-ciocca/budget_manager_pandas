from budget_manager.services import add_transaction, import_rows, summarize
from budget_manager.storage import save_transactions, load_transactions


# Normal case:

def test_add_income_and_expense_then_summarize():
    transactions = []
    add_transaction(transactions, "1000", "work", "income", "2026-11-01")
    add_transaction(transactions, "18.5", "food", "expense", "2026-11-22")
    assert len(transactions) == 2
    assert transactions[0]["id"] == "T001"
    assert transactions[1]["id"] == "T002"
    assert summarize(transactions) == {"income": 1000.0, "expenses": 18.5, "balance": 981.5}


# Boundary and invalid cases:

def test_zero_amount_is_rejected():
    transactions = []
    try:
        add_transaction(transactions, "0", "food", "expense", "2026-11-22")
        assert False, "expected a ValueError for amount 0"
    except ValueError as error:
        assert "greater than 0" in str(error)
    assert transactions == []


def test_negative_amount_is_rejected():
    transactions = []
    try:
        add_transaction(transactions, "-5", "food", "expense", "2026-11-22")
        assert False, "expected a ValueError for a negative amount"
    except ValueError as error:
        assert "greater than 0" in str(error)
    assert transactions == []


def test_unknown_category_is_rejected():
    transactions = []
    try:
        add_transaction(transactions, "10", "banana", "expense", "2026-11-22")
        assert False, "expected a ValueError for an unknown category"
    except ValueError as error:
        assert "banana" in str(error)
    assert transactions == []


def test_summary_of_empty_list_is_zero():
    assert summarize([]) == {"income": 0, "expenses": 0, "balance": 0}


def test_save_and_load_round_trip(tmp_path):
    transactions = []
    add_transaction(transactions, "18.5", "food", "expense", "2026-11-22")
    file_path = tmp_path / "entries.json"
    save_transactions(transactions, file_path)
    loaded = load_transactions(file_path)
    assert loaded == transactions


def test_import_adds_valid_rows_and_reports_invalid_ones():
    transactions = []
    rows = [
        {"date": "2026-11-01", "kind": "income", "category": "work", "amount": "1500", "currency": "EUR"},
        {"date": "2026-11-06", "kind": "expense", "category": "food", "amount": "-12", "currency": "EUR"},
    ]
    added, errors = import_rows(transactions, rows)
    assert added == 1
    assert len(transactions) == 1
    assert errors == ["Row 2: amount must be greater than 0, got -12.0"]