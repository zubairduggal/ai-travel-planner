"""Rate limiting (SlowAPI) & API key authentication (M4)."""

import ipaddress
import logging
import os
import secrets

from fastapi import Depends, Header, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import Settings, get_settings
from app.core.exceptions import UnauthorizedError

logger = logging.getLogger(__name__)


def get_client_identifier(request: Request) -> str:
    """Identify the caller by Firebase UID (when Bearer token is valid) or IP."""
    settings = get_settings()
    auth_header = request.headers.get("Authorization")
    if (
        settings.firebase_auth_enabled
        and auth_header
        and auth_header.startswith("Bearer ")
    ):
        token = auth_header.removeprefix("Bearer ").strip()
        if token:
            try:
                decoded = _verify_firebase_token(
                    token, project_id=settings.firebase_project_id
                )
                uid = decoded.get("uid")
                if uid:
                    return f"firebase:{uid}"
            except UnauthorizedError:
                pass

    if settings.trust_proxy_headers:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            candidate = forwarded.split(",")[0].strip()
            try:
                return str(ipaddress.ip_address(candidate))
            except ValueError:
                pass

    return get_remote_address(request)


def _itinerary_rate_limit() -> str:
    return get_settings().rate_limit_itinerary


def _regenerate_slot_rate_limit() -> str:
    return get_settings().rate_limit_regenerate_slot


def _weather_rate_limit() -> str:
    return get_settings().rate_limit_weather


def _resolve_rate_limit_storage() -> str:
    settings = get_settings()
    if settings.rate_limit_storage_uri != "memory://":
        return settings.rate_limit_storage_uri
    if os.environ.get("REDIS_URL"):
        return settings.redis_url
    logger.warning(
        "Rate limiter using in-memory storage (memory://); "
        "limits will reset on restart."
    )
    return "memory://"


limiter = Limiter(
    key_func=get_client_identifier,
    storage_uri=_resolve_rate_limit_storage(),
    in_memory_fallback_enabled=True,
)


def reset_rate_limiter() -> None:
    """Reset in-memory/configured rate limit counters (useful in tests)."""
    limiter.reset()


async def rate_limit_exceeded_handler(
    request: Request, exc: RateLimitExceeded
) -> JSONResponse:
    """Return standardized JSON error envelope with HTTP 429."""
    detail = getattr(exc, "detail", str(exc))
    return JSONResponse(
        status_code=429,
        content={
            "error": {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": f"Rate limit exceeded: {detail}",
            }
        },
        headers={"Cache-Control": "no-store"},
    )


def _verify_firebase_token(token: str, project_id: str | None = None) -> dict:
    """Verify a Firebase ID token using firebase-admin."""
    try:
        import firebase_admin
        from firebase_admin import auth as firebase_auth
    except ImportError as exc:
        raise UnauthorizedError(
            "Firebase auth is enabled but firebase-admin is not installed."
        ) from exc

    if not firebase_admin._apps:
        options = {"projectId": project_id} if project_id else None
        firebase_admin.initialize_app(options=options)

    try:
        return firebase_auth.verify_id_token(token)
    except Exception as exc:
        raise UnauthorizedError("Invalid or expired Firebase ID token.") from exc


async def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None, alias="Authorization"),
    settings: Settings = Depends(get_settings),
) -> None:
    """Enforce X-API-Key and/or Firebase ID token authentication when configured."""
    expected_key = settings.api_key
    firebase_enabled = settings.firebase_auth_enabled

    if not expected_key and not firebase_enabled:
        return

    if expected_key and x_api_key and secrets.compare_digest(x_api_key, expected_key):
        return

    if firebase_enabled and authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        if token:
            _verify_firebase_token(token, project_id=settings.firebase_project_id)
            return

    raise UnauthorizedError()
