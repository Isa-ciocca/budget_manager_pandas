import pandas as pd


def round_money(table, columns):
    for column in columns:
        table[column] = [round(value, 2) for value in table[column].tolist()]
    return table


def add_helper_columns(valid):
    prepared = valid.copy()
    dates = pd.to_datetime(prepared["date"], format="%Y-%m-%d")
    prepared["month"] = dates.dt.to_period("M").astype(str)
    prepared["income"] = 0.0
    prepared["expenses"] = 0.0
    prepared.loc[prepared["kind"] == "income", "income"] = prepared["amount"]
    prepared.loc[prepared["kind"] == "expense", "expenses"] = prepared["amount"]
    return prepared


def overview(valid):
    prepared = add_helper_columns(valid)
    summary = prepared.groupby("currency", as_index=False).agg(
        transactions=("id", "size"),
        income=("income", "sum"),
        expenses=("expenses", "sum"),
    )
    summary["balance"] = summary["income"] - summary["expenses"]
    return round_money(summary, ["income", "expenses", "balance"])


def monthly_summary(valid):
    prepared = add_helper_columns(valid)
    summary = prepared.groupby(["currency", "month"], as_index=False).agg(
        income=("income", "sum"),
        expenses=("expenses", "sum"),
    )
    summary["balance"] = summary["income"] - summary["expenses"]
    return round_money(summary, ["income", "expenses", "balance"])