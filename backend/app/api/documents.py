from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.schemas.documents import DocumentListResponse, DocumentUploadResponse
from app.services.document_service import document_service
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/documents", tags=["documents"])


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
    content = await file.read()
    try:
        doc_info, chunks = document_service.save_uploaded_pdf(
            filename=file.filename,
            content=content,
            category=category,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    rag_service.index_chunks(chunks)
    return DocumentUploadResponse(
        document=doc_info,
        message=f"Successfully ingested {doc_info.document_name} ({doc_info.chunk_count} chunks).",
    )
