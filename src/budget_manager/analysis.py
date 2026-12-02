import pandas as pd
from budget_manager.validation import validate_category, validate_month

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


def expense_ranking(valid):
    expenses = valid.loc[valid["kind"] == "expense"]
    ranking = expenses.groupby(["currency", "category"], as_index=False).agg(
        total_expenses=("amount", "sum"),
    )
    ranking["currency_total_expenses"] = ranking.groupby("currency")["total_expenses"].transform("sum")
    ranking["percentage_of_currency_expenses"] = (
        ranking["total_expenses"] / ranking["currency_total_expenses"] * 100
    )
    ranking = ranking.sort_values(
        ["currency", "total_expenses", "category"], ascending=[True, False, True]
    )
    return round_money(
        ranking,
        ["total_expenses", "currency_total_expenses", "percentage_of_currency_expenses"],
    )


def currencies_without_expenses(valid):
    summary = overview(valid)
    return summary.loc[summary["expenses"] == 0, "currency"].tolist()


def filter_transactions(valid, month=None, category=None):
    filtered = add_helper_columns(valid)
    if month is not None:
        filtered = filtered.loc[filtered["month"] == validate_month(month)]
    if category is not None:
        filtered = filtered.loc[filtered["category"] == validate_category(category)]
    return filtered[list(valid.columns)]