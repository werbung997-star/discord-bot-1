import os
import re
import bleach
from fastapi import Request, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

_SNOWFLAKE_RE = re.compile(r"^\d{15,20}$")


def require_api_key(request: Request):
    key = request.headers.get("X-API-Key", "")
    expected = os.getenv("BACKEND_API_KEY", "")
    if not expected:
        raise HTTPException(status_code=500, detail="Server-Konfigurationsfehler")
    if key != expected:
        raise HTTPException(status_code=401, detail="Nicht autorisiert")


async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


def sanitize(value: str, max_len: int = 2000) -> str:
    if not isinstance(value, str):
        return ""
    # Nur HTML-Tags entfernen, aber keine Entities escapen (wichtig für URLs mit & )
    cleaned = re.sub(r"<[^>]+>", "", str(value)).strip()
    return cleaned[:max_len]


def sanitize_url(value: str, max_len: int = 2000) -> str:
    """URL-Sanitize: Keine HTML-Tags, keine Entity-Escaping, nur erlaubte Protokolle."""
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if not url:
        return ""
    # Nur https:// und http:// erlauben
    if not re.match(r"^https?://", url):
        return ""
    # HTML-Tags entfernen ohne &amp; Konvertierung
    url = re.sub(r"<[^>]+>", "", url)
    return url[:max_len]


def validate_snowflake(value) -> int | None:
    if value is None:
        return None
    s = str(value).strip()
    if not _SNOWFLAKE_RE.match(s):
        return None
    v = int(s)
    if v < 10000000000000000:
        return None
    return v


def sanitize_embed(embed: dict | None) -> dict | None:
    if not isinstance(embed, dict):
        return None
    allowed_keys = {"title", "description", "color", "author_name", "author_icon",
                    "footer_text", "footer_icon", "thumbnail", "image", "fields"}
    clean = {}
    for k in allowed_keys:
        if k not in embed:
            continue
        if k == "fields":
            fields = embed[k]
            if isinstance(fields, list):
                clean[k] = [
                    {
                        "name": sanitize(f.get("name", ""), 256),
                        "value": sanitize(f.get("value", ""), 1024),
                        "inline": bool(f.get("inline", False)),
                    }
                    for f in fields[:25]
                    if isinstance(f, dict)
                ]
        elif k == "color":
            color = str(embed[k])
            if re.match(r"^#[0-9a-fA-F]{6}$", color):
                clean[k] = color
        else:
            clean[k] = sanitize(str(embed[k]), 1024)
    return clean
