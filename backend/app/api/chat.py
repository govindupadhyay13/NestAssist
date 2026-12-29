from collections import defaultdict
from fastapi import APIRouter, HTTPException
from app.schemas.chat import ChatRequest, ChatResponse, RetrievalMetadata, SourceReference
from app.services.gemini_service import GeminiUnavailableError, gemini_service
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Scoped conversation memory keyed by (family_id, conversation_id)
_CONVERSATION_STORE: dict[tuple[str, str], list[dict]] = defaultdict(list)


@router.post("", response_model=ChatResponse)
def post_chat(payload: ChatRequest) -> ChatResponse:
    conv_key = (payload.family_id, payload.conversation_id or "default")
    history = _CONVERSATION_STORE[conv_key]

    query_category = rag_service.classify_query(payload.message)
    retrieved_chunks = rag_service.retrieve(payload.message)
    tool_results, used_tools = rag_service.run_relevant_tools(
        payload.message, query_category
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

    # Ensure sources are attached from retrieved chunks if Gemini omitted them
    sources = structured.sources
    if not sources and retrieved_chunks:
        sources = [
            SourceReference(
                document_name=c["document_name"],
                page_number=c["page_number"],
                excerpt=c["text"][:220].strip(),
            )
            for c in retrieved_chunks[:2]
        ]

    history.append({"role": "user", "content": payload.message})
    history.append({"role": "assistant", "content": structured.answer})

    return ChatResponse(
        answer=structured.answer,
        confidence=structured.confidence,
        sources=sources,
        limitations=structured.limitations,
        retrieval_metadata=RetrievalMetadata(
            retrieved_chunks=len(retrieved_chunks),
            query_category=query_category,
            used_tools=used_tools,
        ),
    )
