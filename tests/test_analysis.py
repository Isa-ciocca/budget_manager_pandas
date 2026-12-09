import json
from pathlib import Path

import pandas as pd

from budget_manager.analysis import (
    currencies_without_expenses,
    expense_ranking,
    filter_transactions,
    monthly_summary,
    overview,
)
from budget_manager.cli import export_reports
from budget_manager.dataset import InvalidSchemaError, load_transactions_csv, split_valid_invalid
from budget_manager.storage import load_transactions

DATA = Path(__file__).resolve().parent.parent / "data"


def load_valid_sample():
    valid, invalid = split_valid_invalid(load_transactions_csv(DATA / "sample_valid.csv"))
    return valid


# Normal summaries

def test_overview_is_calculated_per_currency():
    summary = overview(load_valid_sample())
    assert summary["currency"].tolist() == ["EUR", "USD"]
    assert summary["transactions"].tolist() == [19, 5]
    assert summary["income"].tolist() == [3200.0, 550.0]
    assert summary["expenses"].tolist() == [2170.25, 130.0]
    assert summary["balance"].tolist() == [1029.75, 420.0]


def test_monthly_summary_by_currency_and_year_month():
    summary = monthly_summary(load_valid_sample())
    assert summary["month"].tolist() == ["2026-10", "2026-11", "2026-10", "2026-11"]
    assert summary["currency"].tolist() == ["EUR", "EUR", "USD", "USD"]
    assert summary["income"].tolist() == [1700.0, 1500.0, 300.0, 250.0]
    assert summary["expenses"].tolist() == [1068.45, 1101.8, 45.0, 85.0]
    assert summary["balance"].tolist() == [631.55, 398.2, 255.0, 165.0]


def test_expense_ranking_and_percentages():
    ranking = expense_ranking(load_valid_sample())
    assert ranking["category"].tolist() == ["rent", "food", "shopping", "gas", "school", "shopping", "food"]
    assert ranking["total_expenses"].tolist() == [1300.0, 239.55, 219.9, 215.8, 195.0, 105.0, 25.0]
    assert ranking["currency_total_expenses"].tolist() == [2170.25] * 5 + [130.0] * 2
    assert ranking["percentage_of_currency_expenses"].tolist() == [59.9, 11.04, 10.13, 9.94, 8.99, 80.77, 19.23]


# Filter

def test_filter_by_month_and_category():
    selected = filter_transactions(load_valid_sample(), month="2026-11", category="food")
    assert selected["id"].tolist() == ["T015", "T018", "T020", "T022"]
    assert overview(selected)["expenses"].tolist() == [134.5, 25.0]


def test_filter_with_invalid_month_is_rejected():
    try:
        filter_transactions(load_valid_sample(), month="2026-13")
        assert False, "expected a ValueError for month 2026-13"
    except ValueError as error:
        assert "YYYY-MM" in str(error)


# Boundary cases

def test_zero_expenses_gives_no_percentage():
    only_income = filter_transactions(load_valid_sample(), category="work")
    assert currencies_without_expenses(only_income) == ["EUR", "USD"]
    assert len(expense_ranking(only_income)) == 0


def test_leap_day_is_valid_but_february_29_in_2026_is_not():
    table = pd.DataFrame({
        "id": ["A1", "A2"],
        "date": ["2024-02-29", "2026-02-29"],
        "kind": ["expense", "expense"],
        "category": ["food", "food"],
        "amount": [0.01, 0.01],
        "currency": ["EUR", "EUR"],
    })
    valid, invalid = split_valid_invalid(table)
    assert valid["id"].tolist() == ["A1"]
    assert invalid["id"].tolist() == ["A2"]


# Invalid data

def test_invalid_sample_rows_are_reported_with_reasons():
    valid, invalid = split_valid_invalid(load_transactions_csv(DATA / "sample_invalid.csv"))
    assert valid["id"].tolist() == ["X001"]
    assert len(invalid) == 14
    reasons = dict(zip(invalid["row"].tolist(), invalid["reason"].tolist()))
    assert reasons[2] == "duplicate id 'X002'"
    assert reasons[3] == "duplicate id 'X002'"
    assert reasons[4] == "date must be a real calendar date as YYYY-MM-DD, got '2026-02-31'"
    assert reasons[6] == "amount must be a number, got 'abc'"
    assert reasons[9] == "amount is empty or NaN"
    assert reasons[10] == "amount must be a finite number, got 'inf'"


def test_missing_columns_are_reported(tmp_path):
    file_path = tmp_path / "missing.csv"
    file_path.write_text("id,date,kind,amount\nT1,2026-10-01,income,5\n", encoding="utf-8")
    try:
        load_transactions_csv(file_path)
        assert False, "expected an InvalidSchemaError for missing columns"
    except InvalidSchemaError as error:
        assert "missing columns: category, currency" in str(error)


def test_missing_file_is_reported(tmp_path):
    try:
        load_transactions_csv(tmp_path / "nope.csv")
        assert False, "expected a FileNotFoundError for a missing file"
    except FileNotFoundError as error:
        assert "does not exist" in str(error)


def test_empty_file_is_reported(tmp_path):
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")
    try:
        load_transactions_csv(empty_file)
        assert False, "expected a ValueError for an empty file"
    except ValueError as error:
        assert "is empty" in str(error)


def test_spaces_around_values_are_ignored_and_duplicates_still_found(tmp_path):
    file_path = tmp_path / "spaces.csv"
    file_path.write_text(
        "id,date,kind,category,amount,currency\n"
        " T1 , 2026-10-01 , income , work , 5 , EUR \n"
        "T1,2026-10-02,expense,food,3,EUR\n"
        " T2 , 2026-10-03 , expense , food , 2.5 , EUR \n",
        encoding="utf-8",
    )
    valid, invalid = split_valid_invalid(load_transactions_csv(file_path))
    assert valid["id"].tolist() == ["T2"]
    assert invalid["reason"].tolist() == ["duplicate id 'T1'", "duplicate id 'T1'"]
    assert overview(valid)["expenses"].tolist() == [2.5]


def test_invalid_json_records_are_rejected(tmp_path):
    file_path = tmp_path / "entries.json"
    records = [{"id": "T001", "date": "2026-02-31", "kind": "income", "category": "work", "amount": 10, "currency": "EUR"}]
    file_path.write_text(json.dumps(records), encoding="utf-8")
    try:
        load_transactions(file_path)
        assert False, "expected a ValueError for an impossible date"
    except ValueError as error:
        assert "2026-02-31" in str(error)


# Export and read back

def test_export_then_read_back(tmp_path):
    input_file = DATA / "sample_valid.csv"
    original_text = input_file.read_text(encoding="utf-8")
    valid = load_valid_sample()
    export_reports(valid, input_file, tmp_path)
    monthly = pd.read_csv(tmp_path / "monthly_summary.csv")
    ranking = pd.read_csv(tmp_path / "category_ranking.csv")
    assert monthly.columns.tolist() == ["currency", "month", "income", "expenses", "balance"]
    assert monthly["balance"].tolist() == [631.55, 398.2, 255.0, 165.0]
    assert ranking.columns.tolist() == [
        "currency", "category", "total_expenses", "currency_total_expenses", "percentage_of_currency_expenses",
    ]
    assert ranking["total_expenses"].tolist() == expense_ranking(valid)["total_expenses"].tolist()
    assert input_file.read_text(encoding="utf-8") == original_text


def test_export_refuses_to_overwrite_the_input_file(tmp_path):
    input_file = tmp_path / "monthly_summary.csv"
    input_file.write_text((DATA / "sample_valid.csv").read_text(encoding="utf-8"), encoding="utf-8")
    original_text = input_file.read_text(encoding="utf-8")
    try:
        export_reports(load_valid_sample(), input_file, tmp_path)
        assert False, "expected a ValueError when the export would overwrite the input"
    except ValueError as error:
        assert "refusing to overwrite" in str(error)
    assert input_file.read_text(encoding="utf-8") == original_text