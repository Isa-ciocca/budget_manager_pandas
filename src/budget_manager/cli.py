import argparse
import sys
from datetime import datetime
from pathlib import Path

from budget_manager.services import add_transaction, import_rows, summarize
from budget_manager.storage import (
    load_transactions,
    save_transactions,
    backup_transactions,
    read_csv_rows,
)

DATA_FILE = Path("entries.json")
BACKUP_FOLDER = Path("backups")


def build_parser():
    parser = argparse.ArgumentParser(description="Personal budget manager")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add a new transaction")
    add.add_argument("amount", help="amount greater than 0, e.g. 18.5")
    add.add_argument("--category", required=True, help="e.g. food, rent, work")
    add.add_argument("--kind", default="expense", help="expense or income (default: expense)")
    add.add_argument(
        "--date",
        default=datetime.now().strftime("%Y-%m-%d"),
        help="date as YYYY-MM-DD (default: today)",
    )

    commands.add_parser("list", help="show all transactions")
    commands.add_parser("summary", help="show total income, expenses and balance")
    commands.add_parser("backup", help="save a timestamped, verified copy of the data")
    import_command = commands.add_parser("import", help="import transactions from a CSV file")
    import_command.add_argument("file", help="path to the CSV file, e.g. ../data/sample_transactions.csv")

    return parser


def main():
    args = build_parser().parse_args()

    try:
        transactions = load_transactions(DATA_FILE)

        if args.command == "add":
            transaction = add_transaction(
                transactions, args.amount, args.category, args.kind, args.date
            )
            save_transactions(transactions, DATA_FILE)
            print(
                f"Added {transaction['id']}: {transaction['kind']} of "
                f"{transaction['amount']:.2f} {transaction['currency']} "
                f"({transaction['category']}, {transaction['date']})"
            )

        elif args.command == "list":
            if not transactions:
                print("No transactions yet.")
            for t in transactions:
                print(
                    f"{t['id']} | {t['date']} | {t['kind']} | "
                    f"{t['category']} | {t['amount']:.2f} {t['currency']}"
                )

        elif args.command == "summary":
            totals = summarize(transactions)
            print(f"Income:   {totals['income']:.2f}")
            print(f"Expenses: {totals['expenses']:.2f}")
            print(f"Balance:  {totals['balance']:.2f}")

        elif args.command == "backup":
            backup_path = backup_transactions(transactions, BACKUP_FOLDER)
            print(f"Backup saved to {backup_path}")

        elif args.command == "import":
            rows = read_csv_rows(args.file)
            added, errors = import_rows(transactions, rows)
            save_transactions(transactions, DATA_FILE)
            print(f"Imported {added} of {len(rows)} rows")
            for message in errors:
                print(message, file=sys.stderr)
            if errors:
                sys.exit(1)

    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)



if __name__ == "__main__":
    main()