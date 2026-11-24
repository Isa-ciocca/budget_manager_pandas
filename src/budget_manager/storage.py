import csv
import json
from datetime import datetime
from pathlib import Path


def load_transactions(path):
    path = Path(path)
    if not path.exists():
        return []
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except ValueError:
        raise ValueError(f"{path} is not valid JSON, fix or delete the file")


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