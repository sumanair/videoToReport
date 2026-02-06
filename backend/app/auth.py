from fastapi import Header, HTTPException
from app.config import get_settings


def require_auth(authorization: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if not settings.auth_enabled:
        return
    token = settings.bearer_token
    if not token:
        raise HTTPException(status_code=500, detail="Auth enabled but no bearer token configured")
    expected = f"Bearer {token}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")
