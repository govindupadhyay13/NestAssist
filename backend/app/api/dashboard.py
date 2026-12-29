from fastapi import APIRouter
from app.data.seed_data import (
    BANK_ACCOUNTS,
    FAMILY_PROFILE,
    INSURANCE,
    INVESTMENTS,
    LIABILITIES,
    RECENT_TRANSACTIONS,
)
from app.schemas.dashboard import (
    DashboardOverviewResponse,
    ExpensesResponse,
    PortfolioResponse,
)
from app.services.financial_tools import (
    calculate_asset_allocation,
    calculate_expense_trends,
    calculate_monthly_expenses,
    calculate_monthly_savings,
    calculate_net_worth,
    calculate_total_assets,
    calculate_total_liabilities,
    generate_dashboard_insights,
    get_upcoming_obligations,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview() -> DashboardOverviewResponse:
    savings = calculate_monthly_savings()
    expenses = calculate_monthly_expenses()
    return DashboardOverviewResponse(
        family_name=FAMILY_PROFILE["family_name"],
        greeting_name="Rahul",
        demo_notice=FAMILY_PROFILE["demo_notice"],
        total_net_worth=float(calculate_net_worth()),
        total_assets=float(calculate_total_assets()),
        total_liabilities=float(calculate_total_liabilities()),
        monthly_savings=savings["monthly_savings"],
        monthly_income=savings["monthly_income"],
        latest_monthly_expenses=expenses["latest_total"],
        asset_allocation=calculate_asset_allocation(),
        monthly_expense_chart=expenses["records"],
        recent_transactions=RECENT_TRANSACTIONS,
        insights=generate_dashboard_insights(),
        upcoming_obligations=get_upcoming_obligations(),
    )


@router.get("/expenses", response_model=ExpensesResponse)
def get_dashboard_expenses() -> ExpensesResponse:
    expenses = calculate_monthly_expenses()
    trends = calculate_expense_trends()
    return ExpensesResponse(
        monthly_records=expenses["records"],
        category_totals=trends["category_totals"],
        trends=trends["trends"],
        average_monthly_spend=trends["average_monthly_spend"],
    )


@router.get("/portfolio", response_model=PortfolioResponse)
def get_dashboard_portfolio() -> PortfolioResponse:
    return PortfolioResponse(
        total_assets=float(calculate_total_assets()),
        total_liabilities=float(calculate_total_liabilities()),
        net_worth=float(calculate_net_worth()),
        bank_accounts={k: float(v) for k, v in BANK_ACCOUNTS.items()},
        investments={k: float(v) for k, v in INVESTMENTS.items()},
        liabilities={k: float(v) for k, v in LIABILITIES.items()},
        insurance={
            "policy_name": INSURANCE["policy_name"],
            "policy_holder": INSURANCE["policy_holder"],
            "coverage_amount": float(INSURANCE["coverage_amount"]),
            "annual_premium": float(INSURANCE["annual_premium"]),
            "renewal_date": str(INSURANCE["renewal_date"]),
        },
        asset_allocation=calculate_asset_allocation(),
    )
