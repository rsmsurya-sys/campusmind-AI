"""
Seed the local CampusMind AI knowledge base from ../knowledge_base/*.pdf.

This uses the exact same ingestion service (pypdf -> LangChain splitter ->
SentenceTransformer -> ChromaDB + SQLite) as the admin POST /upload endpoint.

Run from backend/:
    python seed_knowledge_base.py
"""

import uuid
from pathlib import Path

from app.database.db import init_db, insert_document, list_documents, utc_now_iso
from app.services.embedding_service import embedding_service
from app.services.storage_service import save_pdf

CATEGORY_MAP = {
    "examination_schedule_and_rules.pdf": "Examination",
    "attendance_policy.pdf": "Attendance",
    "fees_and_payment_procedures.pdf": "Fees",
    "scholarships_guide.pdf": "Scholarship",
    "placement_cell_guidelines.pdf": "Placement",
    "hostel_rules_and_facilities.pdf": "Hostel",
    "college_info_and_circulars.pdf": "General enquiry",
}


def main() -> None:
    init_db()
    kb_dir = Path(__file__).resolve().parent.parent / "knowledge_base"
    if not kb_dir.exists():
        print(f"knowledge_base directory not found: {kb_dir}")
        return

    existing_names = {doc["filename"] for doc in list_documents()}
    pdf_files = sorted(kb_dir.glob("*.pdf"))
    if not pdf_files:
        print("No PDF files found in knowledge_base/. Run knowledge_base/generate_sample_pdfs.py first.")
        return

    print(f"Found {len(pdf_files)} PDFs in {kb_dir}")
    for pdf_path in pdf_files:
        if pdf_path.name in existing_names:
            print(f"  [SKIP] {pdf_path.name} already indexed.")
            continue

        category = CATEGORY_MAP.get(pdf_path.name, "General enquiry")
        content = pdf_path.read_bytes()
        doc_id = uuid.uuid4().hex[:12]
        local_path, stored_filename, storage_backend, s3_key = save_pdf(doc_id, pdf_path.name, content)
        pages, chunks = embedding_service.index_pdf(
            pdf_path=local_path,
            doc_id=doc_id,
            filename=pdf_path.name,
            category=category,
        )
        insert_document(
            {
                "doc_id": doc_id,
                "filename": pdf_path.name,
                "stored_filename": stored_filename,
                "category": category,
                "pages_extracted": pages,
                "chunks_indexed": chunks,
                "file_size_bytes": len(content),
                "storage_backend": storage_backend,
                "s3_key": s3_key,
                "uploaded_at": utc_now_iso(),
            }
        )
        print(f"  [OK] {pdf_path.name} -> {category} ({pages} pages, {chunks} chunks)")

    print(f"Total chunks in ChromaDB: {embedding_service.count_chunks()}")


if __name__ == "__main__":
    main()
