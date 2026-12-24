"""
Document storage service supporting local disk and Amazon S3.

On AWS EC2:
    Attach an IAM Role with least-privilege S3 permissions
    (`s3:PutObject`, `s3:GetObject`, `s3:DeleteObject`, `s3:ListBucket`).
    boto3 automatically uses the IAM Role credentials — NEVER hardcode AWS keys.

For local testing against real S3:
    Install AWS CLI and run `aws configure` (or `aws sso login`), then set:
        USE_S3=true
        S3_BUCKET_NAME=<your-bucket-name>
        AWS_REGION=ap-south-1
"""

import logging
import re
from pathlib import Path
from typing import Dict, Optional, Tuple

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config import get_settings

logger = logging.getLogger(__name__)


def sanitize_filename(filename: str) -> str:
    """Strip path traversal characters and keep a safe basename."""
    base = Path(filename).name
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return safe or "document.pdf"


def _get_s3_client():
    settings = get_settings()
    return boto3.client("s3", region_name=settings.aws_region)


def check_s3_status() -> Dict[str, str]:
    """Check whether S3 is enabled and reachable via current IAM role / AWS profile."""
    settings = get_settings()
    if not settings.use_s3:
        return {"mode": "local", "status": "disabled", "bucket": ""}
    if not settings.s3_bucket_name:
        return {"mode": "s3", "status": "missing_bucket_name", "bucket": ""}
    try:
        client = _get_s3_client()
        client.head_bucket(Bucket=settings.s3_bucket_name)
        return {"mode": "s3", "status": "connected", "bucket": settings.s3_bucket_name}
    except (ClientError, BotoCoreError) as exc:
        logger.warning("S3 head_bucket check failed: %s", exc)
        return {"mode": "s3", "status": "unreachable", "bucket": settings.s3_bucket_name}


def upload_bytes_to_s3(doc_id: str, stored_filename: str, original_filename: str, content: bytes) -> str:
    """Upload PDF bytes to private S3 bucket with server-side encryption (SSE-S3)."""
    settings = get_settings()
    prefix = settings.s3_prefix.strip("/")
    s3_key = f"{prefix}/{stored_filename}" if prefix else stored_filename
    safe_name = sanitize_filename(original_filename)

    client = _get_s3_client()
    client.put_object(
        Bucket=settings.s3_bucket_name,
        Key=s3_key,
        Body=content,
        ContentType="application/pdf",
        ServerSideEncryption="AES256",
        Metadata={"doc_id": doc_id, "original_filename": safe_name},
    )
    logger.info("Uploaded %s to s3://%s/%s", stored_filename, settings.s3_bucket_name, s3_key)
    return s3_key


def save_pdf(doc_id: str, original_filename: str, content: bytes) -> Tuple[Path, str, str, Optional[str]]:
    """
    Save an uploaded PDF locally (needed for parsing/indexing) and mirror to S3 when USE_S3=true.

    Returns:
        (local_path, stored_filename, storage_backend, s3_key)
    """
    settings = get_settings()
    safe_name = sanitize_filename(original_filename)
    stored_filename = f"{doc_id}_{safe_name}"
    local_path = settings.upload_path / stored_filename
    local_path.write_bytes(content)

    storage_backend = "local"
    s3_key: Optional[str] = None

    if settings.use_s3 and settings.s3_bucket_name:
        try:
            s3_key = upload_bytes_to_s3(doc_id, stored_filename, original_filename, content)
            storage_backend = "s3+local"
        except (ClientError, BotoCoreError) as exc:
            logger.warning("S3 upload failed, kept local copy: %s", exc)
            s3_key = None

    return local_path, stored_filename, storage_backend, s3_key


def generate_presigned_url(s3_key: str, expires_in: int = 300) -> Optional[str]:
    """Generate a temporary signed URL to download a private PDF from S3."""
    settings = get_settings()
    if not (settings.use_s3 and settings.s3_bucket_name and s3_key):
        return None
    try:
        client = _get_s3_client()
        return client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.s3_bucket_name, "Key": s3_key},
            ExpiresIn=expires_in,
        )
    except (ClientError, BotoCoreError) as exc:
        logger.warning("Failed to generate S3 presigned URL for %s: %s", s3_key, exc)
        return None


def delete_pdf(stored_filename: str, s3_key: Optional[str] = None) -> None:
    """Remove a PDF from local disk and from S3 if present."""
    settings = get_settings()
    local_path = settings.upload_path / stored_filename
    if local_path.exists():
        local_path.unlink(missing_ok=True)

    if settings.use_s3 and settings.s3_bucket_name and s3_key:
        try:
            client = _get_s3_client()
            client.delete_object(Bucket=settings.s3_bucket_name, Key=s3_key)
            logger.info("Deleted s3://%s/%s", settings.s3_bucket_name, s3_key)
        except (ClientError, BotoCoreError) as exc:
            logger.warning("S3 delete failed for %s: %s", s3_key, exc)
