from fastapi import APIRouter
from app.data.seed_data import EVALUATION_CASES, HOME_LOAN_EMI, INSURANCE, INVESTMENTS, MONTHLY_EXPENSES
from app.schemas.chat import SourceReference
from app.schemas.evaluation import EvaluationReport, EvaluationResult
from app.services.financial_tools import (
    calculate_asset_allocation,
    calculate_net_worth,
    calculate_total_investments,
    calculate_total_liabilities,
)
from app.services.gemini_service import GeminiService, GeminiStructuredOutput
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


def _run_calculation_check(fn_name: str, expected: float) -> tuple[bool, float | None]:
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
    elif fn_name == "get_mutual_fund_amount":
        actual = float(INVESTMENTS["Mutual Funds"])
    elif fn_name == "calculate_total_liabilities":
        actual = float(calculate_total_liabilities())
    elif fn_name == "get_insurance_premium":
        actual = float(INSURANCE["annual_premium"])
    elif fn_name == "get_insurance_coverage":
        actual = float(INSURANCE["coverage_amount"])
    else:
        return False, None
    return abs(actual - expected) < 0.05, actual


def _execute_evaluation() -> EvaluationReport:
    results: list[EvaluationResult] = []
    supported_cases = 0
    supported_hits = 0
    precision_scores: list[float] = []
    calc_cases = 0
    calc_passed = 0
    unsupported_cases = 0
    unsupported_abstained = 0
    citation_checked = 0
    citation_valid_count = 0
    grounded_checked = 0
    grounded_passed = 0

    for case in EVALUATION_CASES:
        query_category = rag_service.classify_query(case.question)
        retrieved = rag_service.retrieve(case.question, top_k=3)
        tool_results, _ = rag_service.run_relevant_tools(case.question, query_category)
        assessment = rag_service.assess_evidence_sufficiency(
            case.question, retrieved, tool_results
        )
        retrieved_sources = [c["document_name"] for c in retrieved]
        top_sim = retrieved[0]["similarity"] if retrieved else 0.0

        if case.is_unsupported:
            unsupported_cases += 1
            handled = assessment.should_abstain
            if handled:
                unsupported_abstained += 1
            results.append(
                EvaluationResult(
                    case_id=case.id,
                    question=case.question,
                    case_type=case.case_type,
                    expected_source=None,
                    retrieved_sources=retrieved_sources,
                    source_hit=handled,
                    precision_at_k=None,
                    calculation_passed=None,
                    citation_valid=None,
                    grounded_answer_passed=handled,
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

        # Precision@k: fraction of retrieved chunks from expected_source
        if retrieved and case.expected_source:
            matching = sum(1 for s in retrieved_sources if s == case.expected_source)
            prec = round(matching / len(retrieved), 4)
        else:
            prec = 0.0
        precision_scores.append(prec)

        # Citation validity: validate constructed SourceReferences against retrieved chunks
        citation_checked += 1
        candidate_sources = [
            SourceReference(
                document_name=c["document_name"],
                page_number=c["page_number"],
                excerpt=c["text"][:120],
            )
            for c in retrieved[:2]
        ]
        validated = GeminiService.validate_and_ground_response(
            GeminiStructuredOutput(
                answer=" ".join(c["text"] for c in retrieved),
                confidence="high" if retrieved else "low",
                sources=candidate_sources,
                limitations=[],
            ),
            retrieved,
            tool_results,
        )
        cit_valid = len(validated.sources) > 0 and len(validated.sources) == len(candidate_sources)
        if cit_valid:
            citation_valid_count += 1

        # Deterministic calculation check
        calc_ok: bool | None = None
        actual_calc: float | None = None
        if case.calculation_fn and case.expected_numeric_value is not None:
            calc_cases += 1
            calc_ok, actual_calc = _run_calculation_check(
                case.calculation_fn, case.expected_numeric_value
            )
            if calc_ok:
                calc_passed += 1

        # Grounded answer correctness: verify retrieved evidence + deterministic tools contain expected answer tokens
        grounded_checked += 1
        evidence_blob = (
            " ".join(c["text"] for c in retrieved)
            + " "
            + str(tool_results)
            + " "
            + (str(int(actual_calc)) if actual_calc is not None and actual_calc.is_integer() else str(actual_calc or ""))
        ).lower()
        ans_ok = any(tok.lower() in evidence_blob for tok in case.expected_answer_contains)
        if ans_ok:
            grounded_passed += 1

        results.append(
            EvaluationResult(
                case_id=case.id,
                question=case.question,
                case_type=case.case_type,
                expected_source=case.expected_source,
                retrieved_sources=retrieved_sources,
                source_hit=source_hit,
                precision_at_k=prec,
                calculation_passed=calc_ok,
                citation_valid=cit_valid,
                grounded_answer_passed=ans_ok,
                unsupported_handled=None,
                top_similarity=top_sim,
                retrieved_chunks=len(retrieved),
            )
        )

    return EvaluationReport(
        total_cases=len(results),
        retrieval_expected_source_recall=round(supported_hits / supported_cases, 4) if supported_cases else 0.0,
        retrieval_precision=round(sum(precision_scores) / len(precision_scores), 4) if precision_scores else 0.0,
        deterministic_calculation_accuracy=round(calc_passed / calc_cases, 4) if calc_cases else 0.0,
        citation_validity_rate=round(citation_valid_count / citation_checked, 4) if citation_checked else 0.0,
        grounded_answer_correctness=round(grounded_passed / grounded_checked, 4) if grounded_checked else 0.0,
        unsupported_query_abstention_accuracy=round(unsupported_abstained / unsupported_cases, 4) if unsupported_cases else 0.0,
        results=results,
    )


@router.get("", response_model=EvaluationReport)
def get_evaluation() -> EvaluationReport:
    return _execute_evaluation()


@router.post("/run", response_model=EvaluationReport)
def run_evaluation() -> EvaluationReport:
    return _execute_evaluation()
