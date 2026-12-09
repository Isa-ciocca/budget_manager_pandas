import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from budget_manager.analysis import (
    currencies_without_expenses,
    expense_ranking,
    filter_transactions,
    monthly_summary,
    overview,
)
from budget_manager.dataset import load_transactions_csv, split_valid_invalid
from budget_manager.models import REQUIRED_COLUMNS
from budget_manager.services import add_transaction, import_rows, summarize
from budget_manager.storage import (
    load_transactions,
    save_transactions,
    backup_transactions,
    read_csv_rows,
)

DATA_FILE = Path("entries.json")
BACKUP_FOLDER = Path("backups")
REPORT_FILES = ["monthly_summary.csv", "category_ranking.csv"]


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

    analyse = commands.add_parser("analyse", help="check a CSV file and print the pandas reports")
    analyse.add_argument("file", help="CSV file to analyse, e.g. ../data/sample_valid.csv")
    analyse.add_argument("--month", help="only this year-month, e.g. 2026-11")
    analyse.add_argument("--category", help="only this category, e.g. food")

    export = commands.add_parser("export", help="save the monthly summary and category ranking as CSV files")
    export.add_argument("file", help="CSV file to analyse, e.g. ../data/sample_valid.csv")
    export.add_argument("--output-dir", default="../reports", help="folder for the reports (default: ../reports)")
    export.add_argument("--month", help="only this year-month, e.g. 2026-11")
    export.add_argument("--category", help="only this category, e.g. food")

    export_json = commands.add_parser("export-csv", help="convert entries.json into a new CSV file")
    export_json.add_argument("output", help="new CSV file, e.g. ../data/my_entries.csv")

    return parser


def print_invalid_rows(invalid):
    if len(invalid) == 0:
        print("All rows are valid.")
        return
    print(f"{len(invalid)} invalid row(s) excluded from the analysis (the file was not changed):")
    for row, transaction_id, reason in zip(
        invalid["row"].tolist(), invalid["id"].tolist(), invalid["reason"].tolist()
    ):
        print(f"  Row {row} (id {transaction_id}): {reason}")


def select_transactions(args):
    transactions = load_transactions_csv(args.file)
    valid, invalid = split_valid_invalid(transactions)
    print_invalid_rows(invalid)
    if len(valid) == 0:
        raise ValueError("there are no valid transactions to analyse, fix the rows listed above")
    selected = filter_transactions(valid, args.month, args.category)
    if len(selected) == 0:
        raise ValueError(
            f"no valid transactions match month={args.month or 'all'} and category={args.category or 'all'}"
        )
    return selected


def print_reports(selected, args):
    print(f"\nFilter: month={args.month or 'all'}, category={args.category or 'all'}")
    if args.month or args.category:
        print("\nFiltered transactions")
        print(selected[REQUIRED_COLUMNS].to_string(index=False))
    print("\nOverview (per currency)")
    print(overview(selected).to_string(index=False))
    print("\nMonthly summary (per currency and year-month)")
    print(monthly_summary(selected).to_string(index=False))
    print("\nExpense ranking and category share")
    print("Denominator: total expenses of the same currency in the analysed transactions")
    ranking = expense_ranking(selected)
    if len(ranking) > 0:
        print(ranking.to_string(index=False))
    for currency in currencies_without_expenses(selected):
        print(f"{currency}: total expenses are 0, category percentage is N/A")


def export_reports(selected, input_file, output_dir):
    folder = Path(output_dir)
    if folder.exists() and not folder.is_dir():
        raise ValueError(f"--output-dir {folder} is a file, choose a folder")
    for name in REPORT_FILES:
        if (folder / name).resolve() == Path(input_file).resolve():
            raise ValueError(f"refusing to overwrite the input file {input_file}, choose another --output-dir")
    folder.mkdir(parents=True, exist_ok=True)
    monthly_summary(selected).to_csv(folder / REPORT_FILES[0], index=False)
    expense_ranking(selected).to_csv(folder / REPORT_FILES[1], index=False)
    for name in REPORT_FILES:
        print(f"Saved {folder / name}")


def export_json_to_csv(output):
    output = Path(output)
    if output.exists():
        raise ValueError(f"{output} already exists, choose a new file name")
    if not output.parent.is_dir():
        raise ValueError(f"folder {output.parent} does not exist, create it first")
    records = load_transactions(DATA_FILE)
    if not records:
        raise ValueError(f"{DATA_FILE} has no transactions to export")
    table = pd.DataFrame(records)
    missing = [column for column in REQUIRED_COLUMNS if column not in table.columns]
    if missing:
        raise ValueError(f"records in {DATA_FILE} are missing fields: {', '.join(missing)}")
    table = table[REQUIRED_COLUMNS]
    table.to_csv(output, index=False)
    print(f"Exported {len(table)} record(s) from {DATA_FILE} to {output}")
    valid, invalid = split_valid_invalid(table)
    print_invalid_rows(invalid)


def main():
    args = build_parser().parse_args()

    try:
        if args.command == "analyse":
            selected = select_transactions(args)
            print_reports(selected, args)
            return
        if args.command == "export":
            selected = select_transactions(args)
            export_reports(selected, args.file, args.output_dir)
            return
        if args.command == "export-csv":
            export_json_to_csv(args.output)
            return
        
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

    except FileNotFoundError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)



if __name__ == "__main__":
    main()