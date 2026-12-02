from pathlib import Path

import pandas as pd

from budget_manager.models import REQUIRED_COLUMNS
from budget_manager.validation import (
    validate_id,
    validate_date,
    validate_kind,
    validate_category,
    validate_amount,
    validate_currency,
)

def load_transactions_csv(path):
    path = Path(path)
    if not path.exists():
        raise ValueError(f"file {path} does not exist, check the path")
    if path.read_text(encoding="utf-8").strip() == "":
        raise ValueError(f"file {path} is empty, it needs at least a header row")
    transactions = pd.read_csv(path, encoding="utf-8")
    missing = [column for column in REQUIRED_COLUMNS if column not in transactions.columns]
    if missing:
        raise ValueError(
            f"file {path} is missing columns: {', '.join(missing)} "
            f"(required: {', '.join(REQUIRED_COLUMNS)})"
        )
    if len(transactions) == 0:
        raise ValueError(f"file {path} has a header but no transactions")
    return transactions


VALIDATORS = {
    "id": validate_id,
    "date": validate_date,
    "kind": validate_kind,
    "category": validate_category,
    "amount": validate_amount,
    "currency": validate_currency,
}


def find_duplicate_ids(transactions):
    id_count = transactions.groupby("id")["id"].transform("size")
    return set(transactions.loc[id_count > 1, "id"].tolist())


def find_row_problems(transactions):
    duplicate_ids = find_duplicate_ids(transactions)
    empty = transactions.isna()
    all_problems = []
    for position in range(len(transactions)):
        problems = []
        for column in REQUIRED_COLUMNS:
            if empty[column].iloc[position]:
                problems.append(f"{column} is empty or NaN")
                continue
            raw_value = transactions[column].iloc[position]
            value = str(raw_value).strip()
            try:
                VALIDATORS[column](value)
            except ValueError as error:
                problems.append(str(error))
            if column == "id" and raw_value in duplicate_ids:
                problems.append(f"duplicate id '{value}'")
        all_problems.append("; ".join(problems))
    return all_problems


def split_valid_invalid(transactions):
    checked = transactions.copy()
    checked["row"] = checked.index + 1
    checked["reason"] = find_row_problems(checked)
    valid = checked.loc[checked["reason"] == ""].copy()
    invalid = checked.loc[checked["reason"] != ""].copy()
    valid["amount"] = [float(str(value).strip()) for value in valid["amount"].tolist()]
    return valid, invalid