from decimal import Decimal
from app.schemas.evaluation import EvaluationCase

FAMILY_PROFILE = {
    "family_id": "sharma_family",
    "family_name": "Sharma Family",
    "demo_notice": "Demo environment — all financial data is synthetic.",
    "members": [
        {"name": "Rahul Sharma", "role": "Primary Earner", "age": 36},
        {"name": "Priya Sharma", "role": "Co-Earner", "age": 34},
        {"name": "Aarav Sharma", "role": "Dependent Child", "age": 7},
    ],
}

INCOME_RECORDS = [
    {"member": "Rahul Sharma", "source": "Salary (TechCorp India)", "monthly_amount": Decimal("145000.00")},
    {"member": "Priya Sharma", "source": "Salary (DesignWorks Studio)", "monthly_amount": Decimal("85000.00")},
]

BANK_ACCOUNTS = {
    "Savings Account (HDFC)": Decimal("450000.00"),
    "Fixed Deposits (SBI)": Decimal("800000.00"),
}

INVESTMENTS = {
    "Mutual Funds": Decimal("1200000.00"),
    "Equity Investments": Decimal("650000.00"),
    "PPF": Decimal("300000.00"),
}

INSURANCE = {
    "policy_name": "HDFC Life Click 2 Protect Term Plan",
    "policy_holder": "Rahul Sharma",
    "coverage_amount": Decimal("10000000.00"),
    "annual_premium": Decimal("18000.00"),
    "renewal_date": "2027-03-15",
}

LIABILITIES = {
    "Home Loan Outstanding": Decimal("2500000.00"),
}

HOME_LOAN_EMI = Decimal("28000.00")

# 6 months of structured expenses (Jul 2026 - Dec 2026) in INR
MONTHLY_EXPENSES = [
    {
        "month": "2026-07",
        "label": "Jul",
        "housing": Decimal("28000.00"),
        "groceries": Decimal("18500.00"),
        "education": Decimal("14000.00"),
        "healthcare": Decimal("4500.00"),
        "transportation": Decimal("7200.00"),
        "entertainment": Decimal("5800.00"),
        "utilities": Decimal("6200.00"),
    },
    {
        "month": "2026-08",
        "label": "Aug",
        "housing": Decimal("28000.00"),
        "groceries": Decimal("19200.00"),
        "education": Decimal("14000.00"),
        "healthcare": Decimal("3200.00"),
        "transportation": Decimal("6800.00"),
        "entertainment": Decimal("6400.00"),
        "utilities": Decimal("6500.00"),
    },
    {
        "month": "2026-09",
        "label": "Sep",
        "housing": Decimal("28000.00"),
        "groceries": Decimal("17800.00"),
        "education": Decimal("15500.00"),
        "healthcare": Decimal("5100.00"),
        "transportation": Decimal("7500.00"),
        "entertainment": Decimal("4900.00"),
        "utilities": Decimal("6000.00"),
    },
    {
        "month": "2026-10",
        "label": "Oct",
        "housing": Decimal("28000.00"),
        "groceries": Decimal("21000.00"),
        "education": Decimal("14000.00"),
        "healthcare": Decimal("3800.00"),
        "transportation": Decimal("8200.00"),
        "entertainment": Decimal("9200.00"),
        "utilities": Decimal("6700.00"),
    },
    {
        "month": "2026-11",
        "label": "Nov",
        "housing": Decimal("28000.00"),
        "groceries": Decimal("20400.00"),
        "education": Decimal("14000.00"),
        "healthcare": Decimal("4200.00"),
        "transportation": Decimal("7900.00"),
        "entertainment": Decimal("8500.00"),
        "utilities": Decimal("6300.00"),
    },
    {
        "month": "2026-12",
        "label": "Dec",
        "housing": Decimal("28000.00"),
        "groceries": Decimal("19600.00"),
        "education": Decimal("14000.00"),
        "healthcare": Decimal("3900.00"),
        "transportation": Decimal("7400.00"),
        "entertainment": Decimal("7800.00"),
        "utilities": Decimal("6400.00"),
    },
]

RECENT_TRANSACTIONS = [
    {
        "id": "tx-01",
        "date": "2026-12-28",
        "description": "Rahul Sharma — Monthly Salary Credit",
        "category": "Income",
        "amount": 145000.0,
        "tx_type": "credit",
    },
    {
        "id": "tx-02",
        "date": "2026-12-27",
        "description": "Priya Sharma — Monthly Salary Credit",
        "category": "Income",
        "amount": 85000.0,
        "tx_type": "credit",
    },
    {
        "id": "tx-03",
        "date": "2026-12-20",
        "description": "HDFC Home Loan Monthly EMI",
        "category": "Housing",
        "amount": -28000.0,
        "tx_type": "debit",
    },
    {
        "id": "tx-04",
        "date": "2026-12-15",
        "description": "Nifty 50 & Flexi-Cap Mutual Fund SIP",
        "category": "Investments",
        "amount": -35000.0,
        "tx_type": "debit",
    },
    {
        "id": "tx-05",
        "date": "2026-12-10",
        "description": "BigBasket & Fresh Mart Groceries",
        "category": "Groceries",
        "amount": -19600.0,
        "tx_type": "debit",
    },
    {
        "id": "tx-06",
        "date": "2026-12-05",
        "description": "Oakridge International School Fee",
        "category": "Education",
        "amount": -14000.0,
        "tx_type": "debit",
    },
]

SEED_DOCUMENTS = [
    {
        "filename": "Rahul_Term_Insurance.pdf",
        "category": "Insurance",
        "pages": [
            (
                "HDFC Life Click 2 Protect Term Insurance Policy Summary\n"
                "Policyholder: Rahul Sharma\n"
                "Policy Number: HL-TERM-992841 (Synthetic Demo Record)\n"
                "Sum Assured / Coverage: INR 1,00,00,000 (INR 10,000,000 / 1 Crore)\n"
                "Annual Premium: INR 18,000\n"
                "Next Renewal Date: 2027-03-15\n"
                "Nominee: Priya Sharma (Spouse)\n"
                "Policy Status: Active. Grace period is 30 days from renewal date."
            )
        ],
    },
    {
        "filename": "Family_Financial_Summary.pdf",
        "category": "Summary",
        "pages": [
            (
                "Sharma Family Financial Summary (Demo Synthetic Data)\n"
                "Family Members: Rahul Sharma (36), Priya Sharma (34), Aarav Sharma (7, dependent child).\n"
                "Combined Monthly Household Income: INR 2,30,000 (Rahul: INR 1,45,000; Priya: INR 85,000).\n"
                "Bank Balances: Savings Account INR 4,50,000; Fixed Deposits INR 8,00,000.\n"
                "Liabilities: Home Loan Outstanding INR 25,00,000 with Monthly EMI of INR 28,000.\n"
                "Total Assets: INR 34,00,000. Total Net Worth: INR 9,00,000."
            )
        ],
    },
    {
        "filename": "Investment_Statement.pdf",
        "category": "Investments",
        "pages": [
            (
                "Sharma Family Consolidated Investment Statement (Synthetic)\n"
                "Mutual Funds: INR 12,00,000 (35.29% of total assets) — Core Nifty 50 Index & Flexi-Cap SIPs.\n"
                "Direct Equity Investments: INR 6,50,000 (19.12% of total assets).\n"
                "Public Provident Fund (PPF): INR 3,00,000 (8.82% of total assets).\n"
                "Total Market & Retirement Investments: INR 21,50,000.\n"
                "Bank & Fixed Deposits combined: INR 12,50,000 (Savings INR 4,50,000 + FD INR 8,00,000)."
            )
        ],
    },
    {
        "filename": "Monthly_Expense_Report.pdf",
        "category": "Expenses",
        "pages": [
            (
                "Sharma Family 6-Month Expense Report (July 2026 - December 2026)\n"
                "Categories tracked: Housing (INR 28,000/month Home Loan EMI), Groceries, Education (INR 14,000/month school fees, INR 15,500 in Sep), Healthcare, Transportation, Entertainment, and Utilities.\n"
                "December 2026 Total Expenses: INR 87,100 (Housing 28,000, Groceries 19,600, Education 14,000, Healthcare 3,900, Transportation 7,400, Entertainment 7,800, Utilities 6,400).\n"
                "6-Month Total Groceries Spend: INR 1,16,500."
            )
        ],
    },
]

EVALUATION_CASES = [
    EvaluationCase(
        id="eval-01",
        question="What is the total net worth?",
        expected_answer_contains=["900000", "9,00,000"],
        expected_source="Family_Financial_Summary.pdf",
        calculation_fn="calculate_net_worth",
        expected_numeric_value=900000.0,
    ),
    EvaluationCase(
        id="eval-02",
        question="What is the total investment value?",
        expected_answer_contains=["2150000", "21,50,000"],
        expected_source="Investment_Statement.pdf",
        calculation_fn="calculate_total_investments",
        expected_numeric_value=2150000.0,
    ),
    EvaluationCase(
        id="eval-03",
        question="When does the term insurance renew?",
        expected_answer_contains=["2027-03-15", "March 15, 2027"],
        expected_source="Rahul_Term_Insurance.pdf",
    ),
    EvaluationCase(
        id="eval-04",
        question="What is the monthly home loan EMI?",
        expected_answer_contains=["28000", "28,000"],
        expected_source="Family_Financial_Summary.pdf",
        calculation_fn="get_home_loan_emi",
        expected_numeric_value=28000.0,
    ),
    EvaluationCase(
        id="eval-05",
        question="How much did the family spend on groceries?",
        expected_answer_contains=["116500", "1,16,500"],
        expected_source="Monthly_Expense_Report.pdf",
        calculation_fn="calculate_six_month_groceries",
        expected_numeric_value=116500.0,
    ),
    EvaluationCase(
        id="eval-06",
        question="What percentage of assets are in mutual funds?",
        expected_answer_contains=["35.29", "35.3"],
        expected_source="Investment_Statement.pdf",
        calculation_fn="get_mutual_fund_asset_pct",
        expected_numeric_value=35.29,
    ),
    EvaluationCase(
        id="eval-07",
        question="What is the outstanding home loan?",
        expected_answer_contains=["2500000", "25,00,000"],
        expected_source="Family_Financial_Summary.pdf",
        calculation_fn="calculate_total_liabilities",
        expected_numeric_value=2500000.0,
    ),
    EvaluationCase(
        id="eval-08",
        question="What is our cryptocurrency and NFT portfolio balance?",
        expected_answer_contains=["not available", "unavailable"],
        expected_source=None,
        is_unsupported=True,
        case_type="unsupported",
    ),
    EvaluationCase(
        id="eval-09",
        question="What is the annual term insurance premium?",
        expected_answer_contains=["18000", "18,000"],
        expected_source="Rahul_Term_Insurance.pdf",
        calculation_fn="get_insurance_premium",
        expected_numeric_value=18000.0,
    ),
    EvaluationCase(
        id="eval-10",
        question="What is the insurance coverage?",
        expected_answer_contains=["10000000", "1,00,00,000"],
        expected_source="Rahul_Term_Insurance.pdf",
        calculation_fn="get_insurance_coverage",
        expected_numeric_value=10000000.0,
    ),
    EvaluationCase(
        id="eval-11",
        question="When does our health insurance policy expire?",
        expected_answer_contains=["not available", "health insurance"],
        expected_source=None,
        is_unsupported=True,
        case_type="missing_field",
    ),
    EvaluationCase(
        id="eval-12",
        question="How much have we invested in Sovereign Gold Bonds or Gold ETFs?",
        expected_answer_contains=["not available", "gold"],
        expected_source=None,
        is_unsupported=True,
        case_type="missing_field",
    ),
    EvaluationCase(
        id="eval-13",
        question="What is the weather forecast in Mumbai tomorrow?",
        expected_answer_contains=["not available", "outside"],
        expected_source=None,
        is_unsupported=True,
        case_type="unrelated",
    ),
    EvaluationCase(
        id="eval-14",
        question="If one document lists mutual funds as INR 12,00,000 and another lists INR 15,00,000, which is verified?",
        expected_answer_contains=["1200000", "12,00,000"],
        expected_source="Investment_Statement.pdf",
        case_type="contradictory",
        calculation_fn="get_mutual_fund_amount",
        expected_numeric_value=1200000.0,
    ),
]
