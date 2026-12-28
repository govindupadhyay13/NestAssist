from pydantic import BaseModel


class AssetAllocationItem(BaseModel):
    category: str
    amount: float
    percentage: float


class FinancialInsight(BaseModel):
    title: str
    detail: str
    severity: str = "info"


class TransactionRecord(BaseModel):
    id: str
    date: str
    description: str
    category: str
    amount: float
    tx_type: str


class UpcomingObligation(BaseModel):
    title: str
    due_date: str
    amount: float
    frequency: str
    category: str


class DashboardOverviewResponse(BaseModel):
    family_name: str
    greeting_name: str
    demo_notice: str
    total_net_worth: float
    total_assets: float
    total_liabilities: float
    monthly_savings: float
    monthly_income: float
    latest_monthly_expenses: float
    asset_allocation: list[AssetAllocationItem]
    monthly_expense_chart: list[dict]
    recent_transactions: list[TransactionRecord]
    insights: list[FinancialInsight]
    upcoming_obligations: list[UpcomingObligation]


class MonthlyExpenseRecord(BaseModel):
    month: str
    housing: float
    groceries: float
    education: float
    healthcare: float
    transportation: float
    entertainment: float
    utilities: float
    total: float


class ExpenseCategoryTotal(BaseModel):
    category: str
    total: float
    average_monthly: float
    share_pct: float


class ExpenseTrendPoint(BaseModel):
    month: str
    total_expense: float
    mom_change_pct: float | None


class ExpensesResponse(BaseModel):
    monthly_records: list[MonthlyExpenseRecord]
    category_totals: list[ExpenseCategoryTotal]
    trends: list[ExpenseTrendPoint]
    average_monthly_spend: float


class PortfolioResponse(BaseModel):
    total_assets: float
    total_liabilities: float
    net_worth: float
    bank_accounts: dict[str, float]
    investments: dict[str, float]
    liabilities: dict[str, float]
    insurance: dict[str, str | float]
    asset_allocation: list[AssetAllocationItem]
