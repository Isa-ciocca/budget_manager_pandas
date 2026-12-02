from pathlib import Path

import pandas as pd

from budget_manager.models import REQUIRED_COLUMNS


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