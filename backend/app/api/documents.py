from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.config import settings
from app.schemas.documents import DocumentListResponse, DocumentUploadResponse
from app.services.document_service import document_service
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/documents", tags=["documents"])

READ_CHUNK_BYTES = 64 * 1024  # 64 KB streaming chunks


@router.get("", response_model=DocumentListResponse)
def list_documents() -> DocumentListResponse:
    docs = document_service.list_documents()
    return DocumentListResponse(
        documents=docs,
        total_chunks=sum(d.chunk_count for d in docs),
    )


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(default="Financial Document"),
) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files (.pdf) are allowed.")

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    buffer = bytearray()
    try:
        while True:
            chunk = await file.read(READ_CHUNK_BYTES)
            if not chunk:
                break
            buffer.extend(chunk)
            if len(buffer) > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
                )
    finally:
        await file.close()

    try:
        doc_info, chunks = document_service.save_uploaded_pdf(
            filename=file.filename,
            content=bytes(buffer),
            category=category,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    rag_service.index_chunks(chunks)
    return DocumentUploadResponse(
        document=doc_info,
        message=f"Successfully ingested {doc_info.document_name} ({doc_info.chunk_count} chunks).",
    )
