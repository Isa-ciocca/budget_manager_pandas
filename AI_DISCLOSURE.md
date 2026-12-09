# AI Disclosure – Release 2

## 1. Tool and what it produced
I used Claude (Anthropic, claude.ai) as a step-by-step tutor.
It drafted, one step at a time: the sample CSV files, `dataset.py`, `analysis.py`, the new validators in
`validation.py`, the JSON record check in `storage.py`, the new commands in `cli.py`,
`tests/test_analysis.py`, and first drafts of `README.md`, `DESIGN.md` and this file.
It also ran a strict review that found bugs I then fixed (spaces around values, rows with extra commas,
folder paths, very large amounts).

## 2. Why I used it and what I decided
I started the master with no programming background, and I used AI to learn how to structure a pandas
project while building it. For every step I asked for an explanation of each line, typed the code into my
project, ran it on my Mac, compared the output with the expected result, and committed it
(the history shows one commit per step).

My decisions:
- fix the three points from my Release 1 feedback first (real calendar dates, `nan`/`inf` amounts,
  validating records loaded from JSON);
- keep Release 1 intact and push Release 2 to a new repository that keeps its history;
- mark **both** rows with a duplicated ID as invalid;
- allow EUR, USD and GBP, and convert `entries.json` with an adapter command instead of rewriting storage;
- apply the Errors and Exceptions session: a domain exception (`InvalidSchemaError`), `raise ... from error`,
  and different handling for a bad row and a missing file;
- commit a filtered November export as an extra example.

## 3. Two AI outputs I checked

**Example 1 – invalid sample file**
- Input: `data/sample_invalid.csv`, row X010, meant to test an invalid *kind*.
- Expected: `kind must be 'expense' or 'income', got 'gift'`.
- Actual (first version): the generated row had `gift` in the *category* column, so it tested an invalid
  category twice and no invalid kind.
- Correction: I moved `gift` to the kind column and re-ran `analyse`; row 11 now reports the kind error.

**Example 2 – category totals**
- Input: `data/sample_valid.csv`, EUR food expenses (T003, T006, T009, T015, T018, T020).
- Expected (calculated by hand): 42.30 + 27.15 + 35.60 + 51.20 + 38.40 + 44.90 = 239.55
- Actual: `expense_ranking` printed EUR food `239.55`.
- Correction: none needed, the result matched.

## 4. How my code works
I answered questions about each part myself. The AI corrected the parts I had misunderstood
(for example, I first thought the percentage divided by the number of transactions) and helped me
put my answers into clear English.

**Monthly grouping:** each date is turned into a year-month with `to_period("M")`, so `2026-10-15`
becomes `2026-10` and the same month in different years stays separate. Every amount goes into either an
`income` or an `expenses` column depending on its kind (rent goes in expenses because the money goes out).
Then I group by currency and month together and add up each column, because adding EUR and USD
would give a number that means nothing. The balance is income minus expenses for each group.

**Category percentage:** only expense rows count, because the ranking shows where the money goes.
Each category total is divided by the total expenses of the same currency and multiplied by 100,
for example EUR food 239.55 ÷ 2170.25 × 100 = 11.04%. If a currency has no expenses, the total would be 0
and you cannot divide by zero, so the program prints N/A instead.

**Invalid-row handling:** every row is checked against the rule for each column, and all the problems
found are written in a `reason` column, not only the first one. Rows with a reason are listed in the
terminal and left out of the reports. If two rows share an ID, both are invalid, because I cannot know
which one is the real transaction. The original file is only read, never changed (a test checks this).
A bad row is skipped and the analysis continues, but a missing file stops the program with a clear error.