"""Admin login/logout endpoints using configured ID and password."""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.config import get_settings
from app.database.db import create_admin_session, delete_admin_session, get_analytics_summary
from app.models import AdminLoginRequest, AdminLoginResponse
from app.security import extract_bearer_token, verify_admin_key

router = APIRouter(prefix="/admin", tags=["Admin Auth"])


@router.post("/login", response_model=AdminLoginResponse)
def admin_login(payload: AdminLoginRequest) -> AdminLoginResponse:
    """Validate Admin ID & password from .env and issue a session token."""
    settings = get_settings()
    valid_user = secrets.compare_digest(payload.username.strip(), settings.admin_username)
    valid_pass = secrets.compare_digest(payload.password, settings.admin_password)

    if not (valid_user and valid_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Admin ID or Password.",
        )

    token = secrets.token_urlsafe(32)
    expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=settings.admin_token_ttl_hours)
    ).isoformat()
    create_admin_session(token=token, username=settings.admin_username, expires_at=expires_at)

    return AdminLoginResponse(
        access_token=token,
        token_type="bearer",
        username=settings.admin_username,
        expires_at=expires_at,
    )


@router.post("/logout")
def admin_logout(authorization: Optional[str] = Header(default=None, alias="Authorization")) -> dict:
    """Invalidate the current admin session token."""
    token = extract_bearer_token(authorization)
    if token:
        delete_admin_session(token)
    return {"message": "Logged out successfully."}


@router.get("/analytics")
def admin_analytics(_admin: str = Depends(verify_admin_key)) -> dict:
    """Return anonymized RAG usage and ticket analytics (admin only)."""
    return get_analytics_summary()
