from pydantic import BaseModel


class EvaluationCase(BaseModel):
    id: str
    question: str
    expected_answer_contains: list[str]
    expected_source: str | None = None
    is_unsupported: bool = False
    calculation_fn: str | None = None
    expected_numeric_value: float | None = None


class EvaluationResult(BaseModel):
    case_id: str
    question: str
    expected_source: str | None
    retrieved_sources: list[str]
    source_hit: bool
    calculation_passed: bool | None
    unsupported_handled: bool | None
    top_similarity: float
    retrieved_chunks: int


class EvaluationReport(BaseModel):
    total_cases: int
    retrieval_hit_rate: float
    source_recall: float
    calculation_test_accuracy: float
    unsupported_query_rejection_rate: float
    citation_availability_rate: float
    results: list[EvaluationResult]
