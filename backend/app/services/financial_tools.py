from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
from app.data.seed_data import (
    BANK_ACCOUNTS,
    HOME_LOAN_EMI,
    INCOME_RECORDS,
    INSURANCE,
    INVESTMENTS,
    LIABILITIES,
    MONTHLY_EXPENSES,
)

EXPENSE_CATEGORIES = [
    "housing",
    "groceries",
    "education",
    "healthcare",
    "transportation",
    "entertainment",
    "utilities",
]


def _q(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_total_assets() -> Decimal:
    bank_total = sum(BANK_ACCOUNTS.values(), Decimal("0.00"))
    inv_total = sum(INVESTMENTS.values(), Decimal("0.00"))
    return _q(bank_total + inv_total)


def calculate_total_liabilities() -> Decimal:
    return _q(sum(LIABILITIES.values(), Decimal("0.00")))


def calculate_net_worth() -> Decimal:
    return _q(calculate_total_assets() - calculate_total_liabilities())


def calculate_total_investments() -> Decimal:
    return _q(sum(INVESTMENTS.values(), Decimal("0.00")))


def calculate_asset_allocation() -> list[dict]:
    total_assets = calculate_total_assets()
    combined = {**BANK_ACCOUNTS, **INVESTMENTS}
    allocation = []
    for category, amount in combined.items():
        pct = _q((amount / total_assets) * Decimal("100")) if total_assets > 0 else Decimal("0.00")
        allocation.append(
            {
                "category": category,
                "amount": float(amount),
                "percentage": float(pct),
            }
        )
    return allocation


def calculate_monthly_expenses(month: str | None = None) -> dict:
    records = MONTHLY_EXPENSES
    if month:
        records = [r for r in MONTHLY_EXPENSES if r["month"] == month]
    if not records:
        records = [MONTHLY_EXPENSES[-1]]

    monthly_rows = []
    for r in records:
        total = sum((r[c] for c in EXPENSE_CATEGORIES), Decimal("0.00"))
        row = {
            "month": r["month"],
            "label": r["label"],
            **{c: float(r[c]) for c in EXPENSE_CATEGORIES},
            "total": float(_q(total)),
        }
        monthly_rows.append(row)

    latest = monthly_rows[-1]
    return {
        "latest_month": latest["month"],
        "latest_total": latest["total"],
        "records": monthly_rows,
    }


def calculate_monthly_income() -> Decimal:
    return _q(sum((r["monthly_amount"] for r in INCOME_RECORDS), Decimal("0.00")))


def calculate_monthly_savings() -> dict:
    income = calculate_monthly_income()
    latest_exp = Decimal(str(calculate_monthly_expenses()["latest_total"]))
    savings = _q(income - latest_exp)
    savings_rate = _q((savings / income) * Decimal("100")) if income > 0 else Decimal("0.00")
    return {
        "monthly_income": float(income),
        "monthly_expenses": float(latest_exp),
        "monthly_savings": float(savings),
        "savings_rate_pct": float(savings_rate),
    }


def calculate_expense_trends() -> dict:
    df = pd.DataFrame(
        [
            {
                "month": r["month"],
                "label": r["label"],
                **{c: float(r[c]) for c in EXPENSE_CATEGORIES},
            }
            for r in MONTHLY_EXPENSES
        ]
    )
    df["total"] = df[EXPENSE_CATEGORIES].sum(axis=1)
    df["mom_change_pct"] = df["total"].pct_change() * 100.0

    trends = []
    for _, row in df.iterrows():
        mom = None if pd.isna(row["mom_change_pct"]) else round(float(row["mom_change_pct"]), 2)
        trends.append(
            {
                "month": row["label"],
                "total_expense": round(float(row["total"]), 2),
                "mom_change_pct": mom,
            }
        )

    total_6m = Decimal(str(round(float(df["total"].sum()), 2)))
    category_totals = []
    for cat in EXPENSE_CATEGORIES:
        cat_sum = Decimal(str(round(float(df[cat].sum()), 2)))
        avg_m = _q(cat_sum / Decimal(len(df)))
        share = _q((cat_sum / total_6m) * Decimal("100")) if total_6m > 0 else Decimal("0.00")
        category_totals.append(
            {
                "category": cat.capitalize(),
                "total": float(cat_sum),
                "average_monthly": float(avg_m),
                "share_pct": float(share),
            }
        )

    return {
        "trends": trends,
        "category_totals": category_totals,
        "average_monthly_spend": float(_q(total_6m / Decimal(len(df)))),
    }


def get_upcoming_obligations() -> list[dict]:
    latest_education = float(MONTHLY_EXPENSES[-1]["education"])
    return [
        {
            "title": "Home Loan Monthly EMI (HDFC)",
            "due_date": "2027-01-05",
            "amount": float(HOME_LOAN_EMI),
            "frequency": "Monthly",
            "category": "Liability",
        },
        {
            "title": f"{INSURANCE['policy_name']} Renewal",
            "due_date": str(INSURANCE["renewal_date"]),
            "amount": float(INSURANCE["annual_premium"]),
            "frequency": "Annual",
            "category": "Insurance",
        },
        {
            "title": "School Tuition Fee (Aarav Sharma)",
            "due_date": "2027-01-10",
            "amount": latest_education,
            "frequency": "Monthly",
            "category": "Education",
        },
    ]


def generate_dashboard_insights() -> list[dict]:
    savings = calculate_monthly_savings()
    alloc = calculate_asset_allocation()
    mf = next((a for a in alloc if a["category"] == "Mutual Funds"), None)
    trends = calculate_expense_trends()
    return [
        {
            "title": "Strong Monthly Savings Rate",
            "detail": (
                f"Your family saves INR {savings['monthly_savings']:,.0f}/month "
                f"({savings['savings_rate_pct']}% of INR {savings['monthly_income']:,.0f} combined income)."
            ),
            "severity": "positive",
        },
        {
            "title": "Mutual Funds Lead Asset Mix",
            "detail": (
                f"Mutual Funds represent {mf['percentage']}% (INR {mf['amount']:,.0f}) of "
                f"your INR {float(calculate_total_assets()):,.0f} total assets."
                if mf
                else "Investments are diversified across funds, equities, and PPF."
            ),
            "severity": "info",
        },
        {
            "title": "Upcoming Term Insurance Renewal",
            "detail": (
                f"HDFC Term Insurance (INR {float(INSURANCE['coverage_amount']):,.0f} cover) "
                f"renews on {INSURANCE['renewal_date']} for INR {float(INSURANCE['annual_premium']):,.0f}."
            ),
            "severity": "warning",
        },
    ]
