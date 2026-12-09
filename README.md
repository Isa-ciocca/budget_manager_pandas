# Budget Manager – Release 2 (pandas analysis)

A command-line budget manager. Release 1 recorded income and expenses in `entries.json`.
Release 2 adds a pandas analysis: it reads a transactions CSV, checks data quality,
calculates summaries per currency and exports reports as CSV files.

## Setup

Requirements: Python 3.13 (tested with 3.13.7), pandas (tested with 2.3.2) and pytest.

```
python3 -m pip install pandas pytest
```
The project settings are in `pyproject.toml`.   ← this sentence is not in your file

All commands are run from the `src` folder:

```
cd src
python3 -m budget_manager.cli --help
```

## Input data

CSV with exactly these columns: `id, date, kind, category, amount, currency`.

| Column | Rule |
|---|---|
| id | not empty, no spaces, unique in the file |
| date | a real calendar date written `YYYY-MM-DD` (`2026-02-31` is rejected) |
| kind | `income` or `expense` |
| category | `work`, `school`, `food`, `gas`, `rent`, `shopping` |
| amount | a finite number greater than 0 and at most 1,000,000,000 (`nan`, `inf`, `0`, negatives and text are rejected) |
| currency | `EUR`, `USD` or `GBP` |

Values are compared exactly (case-sensitive): `Food` or `eur` are reported as invalid, not corrected.
Only spaces around a value are ignored.

**Release 1 data (JSON):** `entries.json` can be converted with the `export-csv` command (see below).
Every record loaded from `entries.json` is checked with the same rules.

## Commands

### Analyse a file
```
python3 -m budget_manager.cli analyse ../data/sample_valid.csv
```
Prints the invalid rows (with the reason), then four reports for the valid rows:
an overview, a monthly summary, the expense ranking and each category's share of expenses.

### Filter transactions
```
python3 -m budget_manager.cli analyse ../data/sample_valid.csv --month 2026-11
python3 -m budget_manager.cli analyse ../data/sample_valid.csv --category food
python3 -m budget_manager.cli analyse ../data/sample_valid.csv --month 2026-11 --category food
```

### Export the reports
```
python3 -m budget_manager.cli export ../data/sample_valid.csv
python3 -m budget_manager.cli export ../data/sample_valid.csv --month 2026-11 --output-dir ../reports/november
```
Writes `monthly_summary.csv` and `category_ranking.csv` to `../reports` (or `--output-dir`).
The original transaction file is never changed, and the export refuses to write over it.
Example exports from `sample_valid.csv` are in `reports/`.

### Convert entries.json to CSV
```
python3 -m budget_manager.cli export-csv ../data/my_entries.csv
```
Refuses to overwrite an existing file. `data/my_entries.csv` is an example.

### Release 1 commands (unchanged)
`add`, `list`, `summary`, `backup` and `import` work as in Release 1
(`python3 -m budget_manager.cli add --help` for details).
They now refuse to run if `entries.json` contains an invalid record.

## How the analysis works

- **Currencies are never added together.** Every total and percentage is calculated separately per currency.
- **Monthly summary:** dates are converted to year-month periods (`2026-10`), so the same month in different years stays separate.
- **Category percentage:** category expenses ÷ **total expenses of the same currency in the analysed transactions** × 100.
  When a filter is used, the denominator is the total of the filtered transactions.
  If a currency has no expenses, the program prints `N/A` instead of dividing by zero.
- **Invalid rows** are listed with every reason found and left out of the reports. Nothing in the file is corrected or deleted.
- **Duplicate IDs:** all rows sharing an ID are marked invalid, because there is no way to know which one is correct.

## Examples

```
$ python3 -m budget_manager.cli analyse ../data/sample_valid.csv
All rows are valid.

Filter: month=all, category=all

Overview (per currency)
currency  transactions  income  expenses  balance
     EUR            19  3200.0   2170.25  1029.75
     USD             5   550.0    130.00   420.00
...
```

```
$ python3 -m budget_manager.cli analyse ../data/sample_invalid.csv
14 invalid row(s) excluded from the analysis (the file was not changed):
  Row 2 (id X002): duplicate id 'X002'
  Row 3 (id X002): duplicate id 'X002'
  Row 4 (id X003): date must be a real calendar date as YYYY-MM-DD, got '2026-02-31'
  ...
  Row 10 (id X009): amount must be a finite number, got 'inf'
...
EUR: total expenses are 0, category percentage is N/A
```

```
$ python3 -m budget_manager.cli analyse ../data/sample_valid.csv --month 2025-01
All rows are valid.
error: no valid transactions match month=2025-01 and category=all
```

Row numbers count data rows: row 1 is the first line after the header.
Blank lines are skipped and not counted. A missing file, a folder, a file with missing columns or rows with
extra commas stop the program with a clear error message; invalid rows are reported and the analysis continues.

## Sample data

- `data/sample_valid.csv`: 24 valid transactions, October and November 2026, income and expenses,
  5 categories, two currencies (EUR and USD).
- `data/sample_invalid.csv`: 15 rows, 1 valid and 14 invalid: a duplicate ID (twice), an impossible date,
  a wrong date format, text, zero, negative, `nan` and `inf` amounts, an invalid kind, category and currency,
  an empty ID and an empty amount.
- `data/sample_transactions.csv`: the Release 1 sample for the `import` command.

## Tests

From the main `budget-manager` folder:
```
python3 -m pytest -v
```
(or from `src`: `python3 -m pytest ../tests -v`). Expected result: `22 passed`.
`tests/test_analysis.py` (15 tests) covers normal summaries, filters, boundary cases (zero expenses → N/A,
29 February, the smallest amount), invalid data (invalid sample, missing columns, missing file, empty file,
spaces around values with duplicate IDs, invalid JSON records) and an export/read-back check that also
confirms the input file is unchanged. `tests/test_services.py` (7 tests) covers the Release 1 commands.

## Exit codes

- `0`: success
- `1`: a file or data problem (the message starts with `error:` and says what to fix)
- `2`: wrong command usage (handled by argparse)

## Known limitations

- Amounts in different currencies are not converted, so there is no single grand total across currencies.
- Categories and currencies come from fixed lists in `models.py`; adding one means editing that file.
- pandas reads the text `nan` in a CSV as an empty value, so it is reported as `amount is empty or NaN`.
- The `--month` filter selects one year-month at a time, not a date range.
- `entries.json` is read from the folder the command is run from, so Release 1 commands must be run from `src`.

## Interpretation

Based on `data/sample_valid.csv`:

1. **Rent dominates spending.** Rent is 1300.00 of 2170.25 EUR of expenses (59.90%), more than five times
   the next category (food, 239.55 EUR, 11.04%).
2. **The EUR balance fell from October to November**, from 631.55 to 398.20. Both months have 12 transactions,
   but income dropped by 200 (1700 → 1500, no school income in November) while expenses rose by 33.35
   (1068.45 → 1101.80).

**Limitation:** the data is a small sample created for testing (24 transactions over 2 months, and only 5 in USD),
so these findings describe this sample only, not a real spending pattern.

## Submitted version

Commit: `fd8e758` (all code, data, tests and documentation; the next commit only updates this line)
