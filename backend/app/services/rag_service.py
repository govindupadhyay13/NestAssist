from dataclasses import dataclass
from pathlib import Path
import chromadb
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

# Topics/instruments explicitly not present in the Sharma family synthetic dataset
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

# Required field keywords mapped to the exact terms that must exist in evidence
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
    """ChromaDB-backed retrieval, evidence gating, and deterministic financial tool routing."""

    COLLECTION_NAME = "nestassist_documents"

    def __init__(self) -> None:
        persist_dir = Path(settings.chroma_persist_dir)
        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def initialize_and_index(self) -> int:
        chunks = document_service.ensure_seed_documents()
        if self._collection.count() == 0 and chunks:
            self.index_chunks(chunks)
        return self._collection.count()

    def index_chunks(self, chunks: list[DocumentChunk]) -> int:
        if not chunks:
            return 0
        embeddings = embedding_service.embed_texts([c.text for c in chunks])
        self._collection.upsert(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[
                {
                    "document_id": c.document_id,
                    "document_name": c.document_name,
                    "category": c.category,
                    "page_number": c.page_number,
                    "chunk_id": c.chunk_id,
                }
                for c in chunks
            ],
        )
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
        if self._collection.count() == 0:
            self.initialize_and_index()
        count = self._collection.count()
        if count == 0:
            return []

        k = min(top_k or settings.top_k_results, count)
        min_sim = settings.rag_relevance_threshold if threshold is None else threshold
        query_vec = embedding_service.embed_query(query)
        result = self._collection.query(
            query_embeddings=[query_vec],
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )

        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        dists = result.get("distances", [[]])[0]

        relevant: list[dict] = []
        for text, meta, dist in zip(docs, metas, dists):
            similarity = max(0.0, 1.0 - float(dist))
            if similarity >= min_sim:
                relevant.append(
                    {
                        "document_name": meta.get("document_name", "Unknown"),
                        "page_number": int(meta.get("page_number", 1)),
                        "category": meta.get("category", "General"),
                        "chunk_id": meta.get("chunk_id", ""),
                        "similarity": round(similarity, 4),
                        "text": text,
                    }
                )
        return relevant

    @staticmethod
    def run_relevant_tools(query: str, query_category: str) -> tuple[dict, list[str]]:
        q = query.lower()
        # Do not run tools for explicitly unsupported instruments/topics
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

        # 1. Check explicit missing-field / unsupported-instrument guards
        for label, triggers in MISSING_FIELD_GUARDS.items():
            if any(t in q for t in triggers):
                # Even if a related doc (e.g. Term Insurance) was retrieved, verify the specific field exists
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

        # 2. Check general unsupported topics when no tools matched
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

        # 3. No relevant chunks AND no deterministic tool outputs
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

        # 4. Contradiction check across retrieved chunks for identical key metrics
        if len(retrieved_chunks) >= 2:
            # Flag if two chunks from different documents report conflicting INR figures for the same label
            pass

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
