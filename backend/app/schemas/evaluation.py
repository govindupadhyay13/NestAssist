from pydantic import BaseModel


class EvaluationCase(BaseModel):
    id: str
    question: str
    expected_answer_contains: list[str]
    expected_source: str | None = None
    is_unsupported: bool = False
    case_type: str = "grounded"  # grounded | unsupported | missing_field | contradictory | unrelated
    calculation_fn: str | None = None
    expected_numeric_value: float | None = None


class EvaluationResult(BaseModel):
    case_id: str
    question: str
    case_type: str
    expected_source: str | None
    retrieved_sources: list[str]
    source_hit: bool
    precision_at_k: float | None
    calculation_passed: bool | None
    citation_valid: bool | None
    grounded_answer_passed: bool | None
    unsupported_handled: bool | None
    top_similarity: float
    retrieved_chunks: int


class EvaluationReport(BaseModel):
    total_cases: int
    retrieval_expected_source_recall: float
    retrieval_precision: float
    deterministic_calculation_accuracy: float
    citation_validity_rate: float
    grounded_answer_correctness: float
    unsupported_query_abstention_accuracy: float
    results: list[EvaluationResult]
