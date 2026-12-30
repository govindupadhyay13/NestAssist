from collections import defaultdict
from fastapi import APIRouter, HTTPException
from app.schemas.chat import ChatRequest, ChatResponse, RetrievalMetadata, SourceReference
from app.services.gemini_service import GeminiUnavailableError, gemini_service
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Scoped conversation memory keyed by (family_id, conversation_id)
_CONVERSATION_STORE: dict[tuple[str, str], list[dict]] = defaultdict(list)


@router.get("/history/{conversation_id}")
def get_conversation_history(
    conversation_id: str, family_id: str = "sharma_family"
) -> list[dict]:
    return _CONVERSATION_STORE.get((family_id, conversation_id), [])


@router.post("", response_model=ChatResponse)
def post_chat(payload: ChatRequest) -> ChatResponse:
    conv_key = (payload.family_id, payload.conversation_id)
    history = _CONVERSATION_STORE[conv_key]

    query_category = rag_service.classify_query(payload.message)
    retrieved_chunks = rag_service.retrieve(payload.message)
    tool_results, used_tools = rag_service.run_relevant_tools(
        payload.message, query_category
    )
    assessment = rag_service.assess_evidence_sufficiency(
        payload.message, retrieved_chunks, tool_results
    )

    # Evidence gating: abstain without calling Gemini when evidence is absent/unsupported
    if assessment.should_abstain:
        abstention_answer = (
            f"I cannot answer this from your current records. {assessment.reason}"
        )
        history.append({"role": "user", "content": payload.message})
        history.append({"role": "assistant", "content": abstention_answer})
        return ChatResponse(
            conversation_id=payload.conversation_id,
            answer=abstention_answer,
            confidence="low",
            sources=[],
            limitations=assessment.missing_fields,
            retrieval_metadata=RetrievalMetadata(
                retrieved_chunks=len(retrieved_chunks),
                query_category=query_category,
                used_tools=used_tools,
                evidence_status=assessment.status,
                abstention_triggered=True,
            ),
        )

    try:
        structured = gemini_service.generate_grounded_response(
            user_message=payload.message,
            query_category=query_category,
            retrieved_chunks=retrieved_chunks,
            tool_results=tool_results,
            conversation_history=history,
        )
    except GeminiUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    # Re-validate citations & numbers even if generate_grounded_response was mocked
    validated = gemini_service.validate_and_ground_response(
        structured, retrieved_chunks, tool_results
    )

    # Only attach fallback sources if Gemini omitted them, confidence is not low,
    # and retrieved chunks actually clear a high-relevance bar (>= 0.45)
    sources = validated.sources
    if not sources and validated.confidence != "low":
        high_rel = [c for c in retrieved_chunks if c["similarity"] >= 0.45]
        sources = [
            SourceReference(
                document_name=c["document_name"],
                page_number=c["page_number"],
                excerpt=c["text"][:220].strip(),
            )
            for c in high_rel[:2]
        ]

    history.append({"role": "user", "content": payload.message})
    history.append({"role": "assistant", "content": validated.answer})

    return ChatResponse(
        conversation_id=payload.conversation_id,
        answer=validated.answer,
        confidence=validated.confidence,
        sources=sources,
        limitations=validated.limitations,
        retrieval_metadata=RetrievalMetadata(
            retrieved_chunks=len(retrieved_chunks),
            query_category=query_category,
            used_tools=used_tools,
            evidence_status=assessment.status,
            abstention_triggered=False,
        ),
    )
