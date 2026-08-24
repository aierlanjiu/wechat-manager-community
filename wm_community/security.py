from __future__ import annotations

import hmac
from typing import Optional

from fastapi import Header, HTTPException, Request, status

from .settings import Settings


def _same_secret(actual: Optional[str], expected: str) -> bool:
    return bool(actual) and hmac.compare_digest(actual, expected)


def require_admin(request: Request, x_wm_admin_token: Optional[str] = Header(default=None)) -> None:
    settings: Settings = request.app.state.settings
    if not _same_secret(x_wm_admin_token, settings.admin_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")


def require_write_guard(
    request: Request,
    x_wm_admin_token: Optional[str] = Header(default=None),
    x_wm_csrf: Optional[str] = Header(default=None),
) -> None:
    settings: Settings = request.app.state.settings
    if not _same_secret(x_wm_admin_token, settings.admin_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    if not _same_secret(x_wm_csrf, settings.csrf_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF check failed")
    origin = request.headers.get("origin")
    if not origin or origin not in settings.allowed_origins:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Origin not allowed")
