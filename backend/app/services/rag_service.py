from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
from app.config import settings
from app.services.document_service import DocumentChunk, document_service
from app.services.embedding_service import embedding_service
from app.services.financial_tools import (
    calculate_asset_allocation,
    calculate_expense_trends,
    calculate_monthly_expenses,
    calculate_monthly_savings,
    calculate_net_worth,
    calculate_total_assets,
    calculate_total_investments,
    calculate_total_liabilities,
    get_upcoming_obligations,
)

UNSUPPORTED_TOPICS = (
    "crypto",
    "cryptocurrency",
    "bitcoin",
    "ethereum",
    "nft",
    "car loan",
    "auto loan",
    "credit card",
    "gold etf",
    "sovereign gold",
    "health insurance",
    "medical insurance",
    "mediclaim",
    "vehicle insurance",
    "tax return",
    "itr",
    "weather",
    "recipe",
)

MISSING_FIELD_GUARDS = {
    "health insurance": ("health insurance", "mediclaim", "medical insurance"),
    "car loan": ("car loan", "auto loan", "vehicle loan"),
    "gold": ("gold etf", "sovereign gold", "physical gold"),
    "crypto": ("crypto", "cryptocurrency", "bitcoin", "ethereum", "nft"),
    "credit card": ("credit card",),
}


@dataclass
class EvidenceAssessment:
    status: str  # "sufficient" | "partial" | "insufficient" | "unsupported"
    should_abstain: bool
    reason: str | None
    missing_fields: list[str]


class RAGService:
    """Lightweight persistent NumPy vector store, evidence gating, and financial tool routing."""

    def __init__(self) -> None:
        persist_dir = Path(settings.chroma_persist_dir)
        persist_dir.mkdir(parents=True, exist_ok=True)
        self.store_path = persist_dir / "vector_store.json"
        self._records: dict[str, dict] = self._load_store()

    def _load_store(self) -> dict[str, dict]:
        if self.store_path.exists():
            try:
                return json.loads(self.store_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_store(self) -> None:
        self.store_path.write_text(json.dumps(self._records), encoding="utf-8")

    def initialize_and_index(self) -> int:
        chunks = document_service.ensure_seed_documents()
        if not self._records and chunks:
            self.index_chunks(chunks)
        return len(self._records)

    def index_chunks(self, chunks: list[DocumentChunk]) -> int:
        if not chunks:
            return 0
        embeddings = embedding_service.embed_texts([c.text for c in chunks])
        for chunk, vec in zip(chunks, embeddings):
            self._records[chunk.chunk_id] = {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "document_name": chunk.document_name,
                "category": chunk.category,
                "page_number": chunk.page_number,
                "text": chunk.text,
                "embedding": vec,
            }
        self._save_store()
        return len(chunks)

    @staticmethod
    def classify_query(query: str) -> str:
        q = query.lower()
        if any(w in q for w in ("insurance", "term", "policy", "premium", "coverage", "renew", "expire")):
            return "Insurance"
        if any(w in q for w in ("net worth", "asset", "liability", "liabilities", "loan", "emi", "mutual fund", "equity", "ppf", "portfolio", "wealth", "allocation", "savings")):
            return "Portfolio analytics"
        if any(w in q for w in ("spend", "spent", "expense", "groceries", "transaction", "housing", "education", "utilities", "obligation", "upcoming")):
            return "Transactions"
        if any(w in q for w in ("document", "pdf", "statement", "report", "summary")):
            return "Financial documents"
        return "General financial information"

    def retrieve(
        self, query: str, top_k: int | None = None, threshold: float | None = None
    ) -> list[dict]:
        if not self._records:
            self.initialize_and_index()
        if not self._records:
            return []

        k = min(top_k or settings.top_k_results, len(self._records))
        min_sim = settings.rag_relevance_threshold if threshold is None else threshold
        query_vec = np.array(embedding_service.embed_query(query), dtype=np.float32)

        scored: list[tuple[float, dict]] = []
        for rec in self._records.values():
            doc_vec = np.array(rec["embedding"], dtype=np.float32)
            if doc_vec.shape != query_vec.shape:
                # Dimension mismatch (e.g., store indexed with Gemini 3072-d vs local 384-d):
                # recompute local vector for the record so retrieval remains consistent
                doc_vec = np.array(
                    embedding_service._local_embed(rec["text"]), dtype=np.float32
                )
                if doc_vec.shape != query_vec.shape:
                    continue
            sim = float(np.dot(query_vec, doc_vec))
            if sim >= min_sim:
                scored.append((sim, rec))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "document_name": rec["document_name"],
                "page_number": int(rec["page_number"]),
                "category": rec["category"],
                "chunk_id": rec["chunk_id"],
                "similarity": round(max(0.0, sim), 4),
                "text": rec["text"],
            }
            for sim, rec in scored[:k]
        ]

    @staticmethod
    def run_relevant_tools(query: str, query_category: str) -> tuple[dict, list[str]]:
        q = query.lower()
        if any(topic in q for topic in UNSUPPORTED_TOPICS):
            return {}, []

        results: dict = {}
        used: list[str] = []

        if any(w in q for w in ("net worth", "wealth", "financial position")):
            results["net_worth_inr"] = float(calculate_net_worth())
            results["total_assets_inr"] = float(calculate_total_assets())
            results["total_liabilities_inr"] = float(calculate_total_liabilities())
            used.extend(["calculate_net_worth", "calculate_total_assets", "calculate_total_liabilities"])

        if any(w in q for w in ("asset", "distributed", "allocation", "mutual fund", "equity", "ppf", "investment", "bank", "deposit")):
            results["total_assets_inr"] = float(calculate_total_assets())
            results["total_investments_inr"] = float(calculate_total_investments())
            results["asset_allocation"] = calculate_asset_allocation()
            used.extend(["calculate_total_assets", "calculate_asset_allocation"])

        if any(w in q for w in ("liability", "liabilities", "home loan", "emi")):
            results["total_liabilities_inr"] = float(calculate_total_liabilities())
            used.append("calculate_total_liabilities")

        if any(w in q for w in ("spend", "spent", "expense", "groceries", "last month", "trend")):
            results["monthly_expenses"] = calculate_monthly_expenses()
            results["expense_trends"] = calculate_expense_trends()
            used.extend(["calculate_monthly_expenses", "calculate_expense_trends"])

        if any(w in q for w in ("saving", "savings", "income")):
            results["monthly_savings"] = calculate_monthly_savings()
            used.append("calculate_monthly_savings")

        if any(w in q for w in ("upcoming", "obligation", "due", "renew", "expire", "term insurance")):
            results["upcoming_obligations"] = get_upcoming_obligations()
            used.append("get_upcoming_obligations")

        if not used and query_category == "Portfolio analytics":
            results["net_worth_inr"] = float(calculate_net_worth())
            used.append("calculate_net_worth")

        return results, list(dict.fromkeys(used))

    @staticmethod
    def assess_evidence_sufficiency(
        query: str,
        retrieved_chunks: list[dict],
        tool_results: dict,
    ) -> EvidenceAssessment:
        q = query.lower()
        combined_text = " ".join(c["text"].lower() for c in retrieved_chunks)

        for label, triggers in MISSING_FIELD_GUARDS.items():
            if any(t in q for t in triggers):
                if not any(t in combined_text for t in triggers):
                    return EvidenceAssessment(
                        status="unsupported",
                        should_abstain=True,
                        reason=(
                            f"Information about '{label}' is not available in the Sharma family's "
                            "current financial records or uploaded documents."
                        ),
                        missing_fields=[f"No records or documents found for {label}."],
                    )

        if any(topic in q for topic in UNSUPPORTED_TOPICS) and not tool_results:
            return EvidenceAssessment(
                status="unsupported",
                should_abstain=True,
                reason=(
                    "This question asks about financial products or topics outside the "
                    "family's recorded accounts and uploaded documents."
                ),
                missing_fields=["Requested topic is not covered in the synthetic family dataset."],
            )

        if not retrieved_chunks and not tool_results:
            return EvidenceAssessment(
                status="insufficient",
                should_abstain=True,
                reason=(
                    "No relevant financial documents or portfolio records matched your query "
                    "above the evidence relevance threshold."
                ),
                missing_fields=["Relevant supporting document or financial record."],
            )

        if retrieved_chunks and tool_results:
            return EvidenceAssessment(
                status="sufficient",
                should_abstain=False,
                reason=None,
                missing_fields=[],
            )

        return EvidenceAssessment(
            status="partial" if not retrieved_chunks else "sufficient",
            should_abstain=False,
            reason=None,
            missing_fields=[],
        )


rag_service = RAGService()
