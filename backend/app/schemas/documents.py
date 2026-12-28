from datetime import datetime
from pydantic import BaseModel


class DocumentInfo(BaseModel):
    document_id: str
    document_name: str
    category: str
    upload_date: datetime
    status: str
    chunk_count: int
    size_bytes: int


class DocumentListResponse(BaseModel):
    documents: list[DocumentInfo]
    total_chunks: int


class DocumentUploadResponse(BaseModel):
    document: DocumentInfo
    message: str
