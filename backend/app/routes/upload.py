"""Admin PDF upload & document management endpoints."""

import logging
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.config import get_settings
from app.database.db import delete_document_record, get_document, insert_document, list_documents, utc_now_iso
from app.models import CategoryType, DocumentRecord, UploadResponse
from app.security import verify_admin_key
from app.services.embedding_service import embedding_service
from app.services.search_service import search_service
from app.services.storage_service import delete_pdf, generate_presigned_url, save_pdf

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Documents"])

ALLOWED_MIME_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream"}
PDF_MAGIC_BYTES = b"%PDF-"


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(..., description="College PDF document"),
    category: CategoryType = Form(default="General enquiry"),
    _admin: str = Depends(verify_admin_key),
) -> UploadResponse:
    """
    Admin-only endpoint to upload a college PDF:
    1. Validate extension, MIME type, PDF magic bytes, and size limit.
    2. Save to local storage (and S3 when USE_S3=true).
    3. Extract text, chunk, embed, and store vectors in ChromaDB.
    4. Record document metadata in SQLite and refresh BM25 cache.
    """
    settings = get_settings()
    filename = Path(file.filename or "").name

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files (.pdf) are allowed.",
        )

    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content type '{file.content_type}'. Please upload a valid PDF.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    if not content.startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not appear to be a valid PDF document.",
        )

    doc_id = uuid.uuid4().hex[:12]
    local_path, stored_filename, storage_backend, s3_key = save_pdf(doc_id, filename, content)

    try:
        pages_extracted, chunks_indexed = embedding_service.index_pdf(
            pdf_path=local_path,
            doc_id=doc_id,
            filename=filename,
            category=category,
        )
    except ValueError as exc:
        delete_pdf(stored_filename, s3_key)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        delete_pdf(stored_filename, s3_key)
        logger.exception("Failed to index PDF %s: %s", filename, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process and index the uploaded PDF.",
        ) from exc

    uploaded_at = utc_now_iso()
    record = {
        "doc_id": doc_id,
        "filename": filename,
        "stored_filename": stored_filename,
        "category": category,
        "pages_extracted": pages_extracted,
        "chunks_indexed": chunks_indexed,
        "file_size_bytes": len(content),
        "storage_backend": storage_backend,
        "s3_key": s3_key,
        "uploaded_at": uploaded_at,
    }
    insert_document(record)
    search_service.invalidate_cache()

    return UploadResponse(
        doc_id=doc_id,
        filename=filename,
        category=category,
        pages_extracted=pages_extracted,
        chunks_indexed=chunks_indexed,
        storage_backend=storage_backend,
        s3_key=s3_key,
        uploaded_at=uploaded_at,
        message=f"Successfully indexed '{filename}' ({pages_extracted} pages, {chunks_indexed} chunks).",
    )


@router.get("/documents", response_model=List[DocumentRecord])
def get_documents(_admin: str = Depends(verify_admin_key)) -> List[DocumentRecord]:
    """List all uploaded and indexed college documents (admin only)."""
    return [DocumentRecord(**row) for row in list_documents()]


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, _admin: str = Depends(verify_admin_key)) -> dict:
    """Delete a document from SQLite, ChromaDB, local disk, and S3 (admin only)."""
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found.",
        )

    embedding_service.delete_document_vectors(doc_id)
    delete_pdf(doc["stored_filename"], doc.get("s3_key"))
    delete_document_record(doc_id)
    search_service.invalidate_cache()

    return {"message": f"Deleted '{doc['filename']}' from knowledge base.", "doc_id": doc_id}


@router.get("/documents/{doc_id}/download")
def download_document(doc_id: str, _admin: str = Depends(verify_admin_key)):
    """Return a temporary S3 presigned URL (when stored on S3) or serve the local PDF (admin only)."""
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{doc_id}' not found.",
        )

    if doc.get("s3_key"):
        url = generate_presigned_url(doc["s3_key"], expires_in=300)
        if url:
            return {"storage": "s3", "filename": doc["filename"], "download_url": url, "expires_in": 300}

    settings = get_settings()
    local_path = settings.upload_path / doc["stored_filename"]
    if not local_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored PDF file could not be found on disk or S3.",
        )
    return FileResponse(local_path, media_type="application/pdf", filename=doc["filename"])
