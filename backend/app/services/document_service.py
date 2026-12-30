from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
import uuid
import pymupdf
from app.config import settings
from app.data.seed_data import SEED_DOCUMENTS
from app.schemas.documents import DocumentInfo


@dataclass
class DocumentChunk:
    chunk_id: str
    document_id: str
    document_name: str
    category: str
    page_number: int
    text: str


class DocumentService:
    """Handles PDF ingestion, PyMuPDF text extraction, safe storage, and chunking."""

    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = Path(base_dir or settings.knowledge_base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.base_dir / "_manifest.json"
        self._manifest: dict[str, dict] = self._load_manifest()

    def _load_manifest(self) -> dict[str, dict]:
        if self.manifest_path.exists():
            try:
                data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
                # Prune entries whose backing file no longer exists
                return {
                    k: v
                    for k, v in data.items()
                    if (self.base_dir / v.get("storage_filename", v.get("document_name", ""))).exists()
                }
            except Exception:
                return {}
        return {}

    def _save_manifest(self) -> None:
        tmp_fd, tmp_path = tempfile.mkstemp(dir=str(self.base_dir), suffix=".json.tmp")
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
                json.dump(self._manifest, f, indent=2)
            os.replace(tmp_path, str(self.manifest_path))
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def ensure_seed_documents(self) -> list[DocumentChunk]:
        """Generate synthetic PDF files in knowledge_base/ if missing and return all chunks."""
        changed = False
        for seed in SEED_DOCUMENTS:
            pdf_path = self.base_dir / seed["filename"]
            if not pdf_path.exists():
                doc = pymupdf.open()
                try:
                    for page_text in seed["pages"]:
                        page = doc.new_page()
                        page.insert_text((50, 60), page_text, fontsize=11)
                    doc.save(str(pdf_path))
                finally:
                    doc.close()

            if seed["filename"] not in self._manifest:
                chunks = self.extract_and_chunk_pdf(
                    pdf_path,
                    document_id=seed["filename"],
                    display_name=seed["filename"],
                    category=seed["category"],
                )
                stat = pdf_path.stat()
                self._manifest[seed["filename"]] = {
                    "document_id": seed["filename"],
                    "document_name": seed["filename"],
                    "storage_filename": seed["filename"],
                    "category": seed["category"],
                    "upload_date": datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).isoformat(),
                    "status": "indexed",
                    "chunk_count": len(chunks),
                    "size_bytes": stat.st_size,
                }
                changed = True
        if changed:
            self._save_manifest()
        return self.load_all_chunks()

    def list_documents(self) -> list[DocumentInfo]:
        docs: list[DocumentInfo] = []
        for meta in sorted(
            self._manifest.values(), key=lambda m: m["document_name"].lower()
        ):
            docs.append(
                DocumentInfo(
                    document_id=meta["document_id"],
                    document_name=meta["document_name"],
                    category=meta["category"],
                    upload_date=datetime.fromisoformat(meta["upload_date"]),
                    status=meta["status"],
                    chunk_count=meta["chunk_count"],
                    size_bytes=meta["size_bytes"],
                )
            )
        return docs

    def save_uploaded_pdf(
        self, filename: str, content: bytes, category: str = "Financial Document"
    ) -> tuple[DocumentInfo, list[DocumentChunk]]:
        display_name = Path(filename).name
        if not display_name.lower().endswith(".pdf"):
            raise ValueError("Only PDF files (.pdf) are allowed.")
        max_bytes = settings.max_upload_size_mb * 1024 * 1024
        if len(content) == 0:
            raise ValueError("Uploaded PDF is empty.")
        if len(content) > max_bytes:
            raise ValueError(
                f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB."
            )
        if not content.startswith(b"%PDF"):
            raise ValueError("Invalid PDF file header.")

        # Safe unique storage path prevents filename collisions and path traversal
        safe_stem = re.sub(r"[^A-Za-z0-9._-]", "_", Path(display_name).stem)[:64] or "document"
        doc_id = f"{safe_stem}-{uuid.uuid4().hex[:8]}"
        storage_filename = f"{doc_id}.pdf"
        target = self.base_dir / storage_filename

        # Validate and extract in-memory first so malformed/empty PDFs never leave locked files on disk
        chunks = self.extract_and_chunk_pdf_bytes(
            content=content,
            document_id=doc_id,
            display_name=display_name,
            category=category,
        )
        if not chunks:
            raise ValueError("No extractable text found in the uploaded PDF.")

        try:
            target.write_bytes(content)
        except Exception:
            target.unlink(missing_ok=True)
            raise

        info = DocumentInfo(
            document_id=doc_id,
            document_name=display_name,
            category=category,
            upload_date=datetime.now(timezone.utc),
            status="indexed",
            chunk_count=len(chunks),
            size_bytes=len(content),
        )
        self._manifest[doc_id] = {
            "document_id": info.document_id,
            "document_name": info.document_name,
            "storage_filename": storage_filename,
            "category": info.category,
            "upload_date": info.upload_date.isoformat(),
            "status": info.status,
            "chunk_count": info.chunk_count,
            "size_bytes": info.size_bytes,
        }
        self._save_manifest()
        return info, chunks

    def load_all_chunks(self) -> list[DocumentChunk]:
        all_chunks: list[DocumentChunk] = []
        for meta in self._manifest.values():
            storage_name = meta.get("storage_filename", meta["document_name"])
            pdf_path = self.base_dir / storage_name
            if pdf_path.exists():
                all_chunks.extend(
                    self.extract_and_chunk_pdf(
                        pdf_path,
                        document_id=meta["document_id"],
                        display_name=meta["document_name"],
                        category=meta["category"],
                    )
                )
        return all_chunks

    def extract_and_chunk_pdf_bytes(
        self,
        content: bytes,
        document_id: str,
        display_name: str,
        category: str,
    ) -> list[DocumentChunk]:
        try:
            doc = pymupdf.open(stream=content, filetype="pdf")
        except Exception as exc:
            raise ValueError(f"Malformed or unreadable PDF file: {exc}") from exc
        return self._extract_doc_chunks(doc, document_id, display_name, category)

    def extract_and_chunk_pdf(
        self,
        pdf_path: Path,
        document_id: str,
        display_name: str,
        category: str,
    ) -> list[DocumentChunk]:
        try:
            doc = pymupdf.open(str(pdf_path))
        except Exception as exc:
            raise ValueError(f"Malformed or unreadable PDF file: {exc}") from exc
        return self._extract_doc_chunks(doc, document_id, display_name, category)

    def _extract_doc_chunks(
        self,
        doc: pymupdf.Document,
        document_id: str,
        display_name: str,
        category: str,
    ) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        chunk_counter = 0

        try:
            for page_idx in range(len(doc)):
                raw_text = doc[page_idx].get_text("text")
                cleaned = self._clean_text(raw_text)
                if not cleaned:
                    continue
                for piece in self._chunk_by_tokens(
                    cleaned,
                    target_tokens=settings.chunk_tokens,
                    overlap_tokens=settings.chunk_overlap_tokens,
                ):
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"{document_id}::p{page_idx + 1}::c{chunk_counter}",
                            document_id=document_id,
                            document_name=display_name,
                            category=category,
                            page_number=page_idx + 1,
                            text=piece,
                        )
                    )
                    chunk_counter += 1
        except Exception as exc:
            raise ValueError(f"Failed to parse PDF pages: {exc}") from exc
        finally:
            doc.close()

        return chunks

    @staticmethod
    def _clean_text(text: str) -> str:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _chunk_by_tokens(
        text: str, target_tokens: int = 500, overlap_tokens: int = 80
    ) -> list[str]:
        words = text.split()
        if not words:
            return []
        if len(words) <= target_tokens:
            return [text]

        chunks: list[str] = []
        step = max(1, target_tokens - overlap_tokens)
        for start in range(0, len(words), step):
            segment = " ".join(words[start : start + target_tokens])
            chunks.append(segment)
            if start + target_tokens >= len(words):
                break
        return chunks


document_service = DocumentService()
