# Budget Manager

A command-line tool to record income and expenses, list them, see a summary, and make safe backups.

## Setup

Requirements: Python 3.13 (tested with 3.13.7) and pytest.

```
python3 -m pip install pytest
```

## How to run

All commands are run from the `src` folder:

```
cd src
python3 -m budget_manager.cli --help
```

| Command | What it does |
|---|---|
| `add AMOUNT --category CAT [--kind expense/income] [--date YYYY-MM-DD]` | Adds a transaction. Kind defaults to `expense`, date defaults to today. |
| `list` | Shows all transactions. |
| `summary` | Shows total income, total expenses and balance. |
| `backup` | Saves a timestamped, verified copy to `backups/`. |
| `import FILE` | Imports transactions from a CSV file. Valid rows are added; invalid rows are skipped and reported as `Row N: reason`. |

Allowed categories: work, school, food, gas, rent, shopping. Currency: EUR.

## Example

```
$ python3 -m budget_manager.cli add 1000 --category work --kind income --date 2026-11-01
Added T001: income of 1000.00 EUR (work, 2026-11-01)

$ python3 -m budget_manager.cli add 18.5 --category food
Added T002: expense of 18.50 EUR (food, 2026-11-22)

$ python3 -m budget_manager.cli summary
Income:   1000.00
Expenses: 18.50
Balance:  981.50

$ python3 -m budget_manager.cli add 18.5 --category banana
error: category 'banana' is not allowed
```

## How to test

From the `src` folder:

```
python3 -m pytest ../tests -v
```

Expected result: `7 passed`. The tests cover one normal case (add income + expense, then summarize), an import with one valid and one invalid row, boundary and invalid cases (amount 0, negative amount, unknown category, empty summary), and a save/load round trip.

## Sample data

`data/sample_transactions.csv` contains 10 rows. Rows 1–4 are valid. Rows 5–10 each break one rule:

| Row | Problem | Expected error |
|---|---|---|
| 5 | amount -12 | amount must be greater than 0 |
| 6 | amount 0 | amount must be greater than 0 |
| 7 | category banana | category 'banana' is not allowed |
| 8 | date 22/11/2026 | date must look like YYYY-MM-DD |
| 9 | kind gift | kind must be 'expense' or 'income' |
| 10 | amount abc | amount must be a number |

Import it from the `src` folder:

```
python3 -m budget_manager.cli import ../data/sample_transactions.csv
```

Expected output: `Imported 4 of 10 rows`, followed by one error line for each of rows 5–10 (on stderr), and exit code 1.

## Exit codes

- `0`: success
- `1`: invalid input or a file problem (message printed to stderr)
- `2`: wrong command usage (handled by argparse)

## Scheduled backup (cron draft)

Runs the backup every day at 21:00, using absolute paths and the explicit Python interpreter:

```
0 21 * * * cd "/Users/isabelciocca/Desktop/Master/Programming with Python/Practice 2/budget-manager/src" && /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m budget_manager.cli backup >> backup.log 2>&1
```

## Failure checklist

- **Exit code:** 0 = backup created and verified; 1 = backup failed (reason in `backup.log`).
- **Retry:** `backup` is safe to retry, because every run creates a new timestamped file and never overwrites an existing backup. `add` and `import` must never be retried automatically, because they would create duplicate transactions.
- **Verification:** after writing, the backup is read back and compared with the original data.
- **Alerting:** errors are written to stderr, which the cron line saves in `backup.log`.
- **Lock:** there is no lock file yet (see limitations).

## Known limitations

- Dates are checked for format and ranges only, so `2026-02-31` is accepted.
- The data file `entries.json` is created in the folder the command is run from, so always run from `src`.
- Running `import` twice on the same file adds the valid rows twice (there is no duplicate check).
- No undo, no lock file against two backups running at the same time, and only EUR is supported.