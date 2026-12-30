from typing import Literal
from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    document_name: str
    page_number: int = 1
    excerpt: str


class RetrievalMetadata(BaseModel):
    retrieved_chunks: int
    query_category: str = "General financial information"
    used_tools: list[str] = Field(default_factory=list)
    evidence_status: Literal["sufficient", "partial", "insufficient", "unsupported"] = "sufficient"
    abstention_triggered: bool = False


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    family_id: str = Field(default="sharma_family", max_length=64)
    conversation_id: str = Field(default="default", min_length=1, max_length=64)


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    confidence: Literal["high", "medium", "low"]
    sources: list[SourceReference] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    retrieval_metadata: RetrievalMetadata
