from fastapi import APIRouter
from app.data.seed_data import EVALUATION_CASES, HOME_LOAN_EMI, INSURANCE, MONTHLY_EXPENSES
from app.schemas.evaluation import EvaluationReport, EvaluationResult
from app.services.financial_tools import (
    calculate_asset_allocation,
    calculate_net_worth,
    calculate_total_investments,
    calculate_total_liabilities,
)
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


def _run_calculation_check(fn_name: str, expected: float) -> bool:
    if fn_name == "calculate_net_worth":
        actual = float(calculate_net_worth())
    elif fn_name == "calculate_total_investments":
        actual = float(calculate_total_investments())
    elif fn_name == "get_home_loan_emi":
        actual = float(HOME_LOAN_EMI)
    elif fn_name == "calculate_six_month_groceries":
        actual = float(sum(m["groceries"] for m in MONTHLY_EXPENSES))
    elif fn_name == "get_mutual_fund_asset_pct":
        mf = next(a for a in calculate_asset_allocation() if a["category"] == "Mutual Funds")
        actual = mf["percentage"]
    elif fn_name == "calculate_total_liabilities":
        actual = float(calculate_total_liabilities())
    elif fn_name == "get_insurance_premium":
        actual = float(INSURANCE["annual_premium"])
    elif fn_name == "get_insurance_coverage":
        actual = float(INSURANCE["coverage_amount"])
    else:
        return False
    return abs(actual - expected) < 0.05


def _execute_evaluation() -> EvaluationReport:
    results: list[EvaluationResult] = []
    supported_cases = 0
    supported_hits = 0
    calc_cases = 0
    calc_passed = 0
    unsupported_cases = 0
    unsupported_rejected = 0
    citation_hits = 0

    for case in EVALUATION_CASES:
        retrieved = rag_service.retrieve(case.question, top_k=3)
        retrieved_sources = [c["document_name"] for c in retrieved]
        top_sim = retrieved[0]["similarity"] if retrieved else 0.0

        if case.is_unsupported:
            unsupported_cases += 1
            # Unsupported query should either retrieve 0 chunks above a strict threshold or have low top similarity
            strict_chunks = rag_service.retrieve(case.question, top_k=3, threshold=0.45)
            handled = len(strict_chunks) == 0
            if handled:
                unsupported_rejected += 1
            results.append(
                EvaluationResult(
                    case_id=case.id,
                    question=case.question,
                    expected_source=None,
                    retrieved_sources=retrieved_sources,
                    source_hit=handled,
                    calculation_passed=None,
                    unsupported_handled=handled,
                    top_similarity=top_sim,
                    retrieved_chunks=len(retrieved),
                )
            )
            continue

        supported_cases += 1
        source_hit = case.expected_source in retrieved_sources if case.expected_source else False
        if source_hit:
            supported_hits += 1
        if retrieved:
            citation_hits += 1

        calc_ok: bool | None = None
        if case.calculation_fn and case.expected_numeric_value is not None:
            calc_cases += 1
            calc_ok = _run_calculation_check(case.calculation_fn, case.expected_numeric_value)
            if calc_ok:
                calc_passed += 1

        results.append(
            EvaluationResult(
                case_id=case.id,
                question=case.question,
                expected_source=case.expected_source,
                retrieved_sources=retrieved_sources,
                source_hit=source_hit,
                calculation_passed=calc_ok,
                unsupported_handled=None,
                top_similarity=top_sim,
                retrieved_chunks=len(retrieved),
            )
        )

    total = len(results)
    hit_rate = round(supported_hits / supported_cases, 4) if supported_cases else 0.0
    calc_acc = round(calc_passed / calc_cases, 4) if calc_cases else 0.0
    unsup_rate = round(unsupported_rejected / unsupported_cases, 4) if unsupported_cases else 0.0
    cite_rate = round(citation_hits / supported_cases, 4) if supported_cases else 0.0

    return EvaluationReport(
        total_cases=total,
        retrieval_hit_rate=hit_rate,
        source_recall=hit_rate,
        calculation_test_accuracy=calc_acc,
        unsupported_query_rejection_rate=unsup_rate,
        citation_availability_rate=cite_rate,
        results=results,
    )


@router.get("", response_model=EvaluationReport)
def get_evaluation() -> EvaluationReport:
    return _execute_evaluation()


@router.post("/run", response_model=EvaluationReport)
def run_evaluation() -> EvaluationReport:
    return _execute_evaluation()
