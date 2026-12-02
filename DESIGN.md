# Design – Release 2

## Cleaning decision: report invalid rows, never fix them

Every row is checked against all six column rules, and every problem found is written into a `reason` column.
Rows with a reason are listed in the terminal and left out of the reports; the original file is never changed.

The only change made to a value is removing spaces around it, because that cannot change its meaning.
Upper/lower case is not changed: `eur` could be a typo for `EUR`, but correcting it silently would hide
a data-entry problem, so it is reported instead.

**Duplicate IDs:** when an ID appears more than once, *all* rows with that ID are marked invalid,
not only the second one. The file gives no way to know which of the two is the real transaction,
and keeping the first would be a silent guess.

## Architectural choice: one job per module, one set of rules

| Module | Responsibility |
|---|---|
| `models.py` | allowed values and the required columns |
| `validation.py` | one function per field rule, collected in `VALIDATORS` |
| `dataset.py` | load the CSV (file, empty and column checks) and split valid/invalid rows |
| `analysis.py` | the pandas reports: overview, monthly summary, ranking, filter |
| `storage.py` | Release 1 JSON storage, now validating every record on load |
| `cli.py` | commands, printing and CSV export only |

The same `VALIDATORS` dictionary is used for CSV rows, `entries.json` records and (through the same functions)
the Release 1 `add` and `import` commands, so the rules can never disagree between input paths.
The analysis functions take a DataFrame and return a DataFrame, without printing or reading files,
so the tests can call them directly with known data.

**JSON adapter:** Release 1 stores data as JSON. Instead of rewriting storage, the `export-csv` command
converts `entries.json` into a CSV with the same six columns, which `analyse` and `export` then read.
This keeps Release 1 working unchanged and gives Release 2 a single input format.