"""
Migrate existing locally stored PDF documents to Amazon S3 and update SQLite.

Prerequisites:
1. Create a private S3 bucket (SSE-S3 encryption enabled, Block Public Access ON).
2. Configure AWS credentials via EC2 IAM Role (recommended) or `aws configure`.
3. Update backend/.env:
       USE_S3=true
       S3_BUCKET_NAME=<your-bucket-name>
       AWS_REGION=ap-south-1
4. Run from backend/:
       .\.venv\Scripts\python.exe migrate_local_to_s3.py
"""

import sys

from app.config import get_settings
from app.database.db import get_connection, init_db, list_documents
from app.services.storage_service import check_s3_status, upload_bytes_to_s3


def main() -> None:
    settings = get_settings()
    init_db()

    if not settings.use_s3:
        print("[ERROR] USE_S3 is false in backend/.env. Set USE_S3=true and S3_BUCKET_NAME first.")
        sys.exit(1)

    status = check_s3_status()
    if status["status"] != "connected":
        print(f"[ERROR] Cannot reach S3 bucket '{settings.s3_bucket_name}' (status: {status['status']}).")
        print("Ensure AWS credentials/IAM role are configured and the bucket exists in region", settings.aws_region)
        sys.exit(1)

    docs = list_documents()
    if not docs:
        print("No documents found in SQLite.")
        return

    migrated = 0
    for doc in docs:
        if doc.get("s3_key") and "s3" in (doc.get("storage_backend") or ""):
            print(f"  [SKIP] {doc['filename']} already on S3 ({doc['s3_key']})")
            continue

        local_path = settings.upload_path / doc["stored_filename"]
        if not local_path.exists():
            print(f"  [WARN] Local file missing for {doc['filename']}: {local_path}")
            continue

        content = local_path.read_bytes()
        s3_key = upload_bytes_to_s3(
            doc_id=doc["doc_id"],
            stored_filename=doc["stored_filename"],
            original_filename=doc["filename"],
            content=content,
        )
        with get_connection() as conn:
            conn.execute(
                "UPDATE documents SET storage_backend = 's3+local', s3_key = ? WHERE doc_id = ?",
                (s3_key, doc["doc_id"]),
            )
        migrated += 1
        print(f"  [OK] {doc['filename']} -> s3://{settings.s3_bucket_name}/{s3_key}")

    print(f"\nDone! Migrated {migrated} document(s) to Amazon S3 bucket '{settings.s3_bucket_name}'.")


if __name__ == "__main__":
    main()
