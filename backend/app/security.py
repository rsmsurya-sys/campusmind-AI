"""Admin authentication supporting ID/Password login session tokens (and optional X-Admin-Key)."""

import secrets
from typing import Optional

from fastapi import Header, HTTPException, status

from app.config import get_settings
from app.database.db import get_valid_admin_session


def extract_bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def verify_admin_key(
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
) -> str:
    """
    Protect admin endpoints (document upload, deletion, full ticket list/updates).
    Accepts either:
    - Authorization: Bearer <token> obtained from POST /admin/login (used by frontend UI)
    - X-Admin-Key: <ADMIN_API_KEY> (optional API automation access)
    """
    token = extract_bearer_token(authorization)
    if token:
        session = get_valid_admin_session(token)
        if session:
            return session["username"]
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin session expired or invalid. Please log in again.",
        )

    settings = get_settings()
    if x_admin_key and secrets.compare_digest(x_admin_key, settings.admin_api_key):
        return settings.admin_username

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Admin login required. Please sign in with your Admin ID and password.",
    )
