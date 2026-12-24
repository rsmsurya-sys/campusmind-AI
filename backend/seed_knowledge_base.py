"""
Seed the CampusMind AI knowledge base from ../knowledge_base/*.pdf.

Reusable from both CLI (`python seed_knowledge_base.py`) and FastAPI startup
(`AUTO_SEED_ON_EMPTY=true` for ephemeral free-tier demos like Render).
"""

import logging
import uuid
from pathlib import Path

from app.database.db import init_db, insert_document, list_documents, utc_now_iso
from app.services.embedding_service import embedding_service
from app.services.storage_service import save_pdf

logger = logging.getLogger(__name__)

CATEGORY_MAP = {
    "examination_schedule_and_rules.pdf": "Examination",
    "attendance_policy.pdf": "Attendance",
    "fees_and_payment_procedures.pdf": "Fees",
    "scholarships_guide.pdf": "Scholarship",
    "placement_cell_guidelines.pdf": "Placement",
    "hostel_rules_and_facilities.pdf": "Hostel",
    "college_info_and_circulars.pdf": "General enquiry",
}


def seed_knowledge_base(skip_existing: bool = True) -> int:
    """Index sample PDFs from knowledge_base/ into SQLite + active vector store."""
    init_db()
    kb_dir = Path(__file__).resolve().parent.parent / "knowledge_base"
    if not kb_dir.exists():
        logger.warning("knowledge_base directory not found: %s", kb_dir)
        return 0

    existing_names = {doc["filename"] for doc in list_documents()} if skip_existing else set()
    pdf_files = sorted(kb_dir.glob("*.pdf"))
    if not pdf_files:
        logger.warning("No PDF files found in %s", kb_dir)
        return 0

    seeded = 0
    for pdf_path in pdf_files:
        if pdf_path.name in existing_names:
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
        seeded += 1
        print(f"  [OK] {pdf_path.name} -> {category} ({pages} pages, {chunks} chunks)")

    return seeded


def main() -> None:
    count = seed_knowledge_base(skip_existing=True)
    print(f"Seeded {count} new document(s). Total chunks indexed: {embedding_service.count_chunks()}")


if __name__ == "__main__":
    main()
