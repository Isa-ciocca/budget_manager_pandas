import csv
import json
from datetime import datetime
from pathlib import Path
from budget_manager.models import REQUIRED_COLUMNS
from budget_manager.validation import VALIDATORS


def load_transactions(path):
    path = Path(path)
    if not path.exists():
        return []
    try:
        with open(path, encoding="utf-8") as f:
            records = json.load(f)
    except ValueError as error:
        raise ValueError(f"{path} is not valid JSON, fix or delete the file") from error
    check_records(records, path)
    return records


def check_records(records, path):
    if not isinstance(records, list):
        raise ValueError(f"{path} must contain a list of transactions")
    problems = []
    seen_ids = set()
    for number, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            problems.append(f"record {number} is not a transaction")
            continue
        missing = [column for column in REQUIRED_COLUMNS if column not in record]
        if missing:
            problems.append(f"record {number} is missing {', '.join(missing)}")
            continue
        for column in REQUIRED_COLUMNS:
            try:
                VALIDATORS[column](str(record[column]).strip())
            except ValueError as error:
                problems.append(f"record {number}: {error}")
        if record["id"] in seen_ids:
            problems.append(f"record {number}: duplicate id '{record['id']}'")
        seen_ids.add(record["id"])
    if problems:
        raise ValueError(f"{path} has invalid records, fix or delete the file: " + "; ".join(problems))


def save_transactions(transactions, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(transactions, f, indent=2)


def backup_transactions(transactions, backup_folder):
    folder = Path(backup_folder)
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = folder / f"entries-{timestamp}.json"
    if backup_path.exists():
        raise ValueError(f"backup {backup_path} already exists, try again in a second")
    save_transactions(transactions, backup_path)
    if load_transactions(backup_path) != transactions:
        raise ValueError(f"backup verification failed for {backup_path}")
    return backup_path


def read_csv_rows(path):
    path = Path(path)
    if not path.exists():
        raise ValueError(f"file {path} does not exist")
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))