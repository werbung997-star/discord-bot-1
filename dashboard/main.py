from dotenv import load_dotenv
load_dotenv("dev.env")

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from database.connection import init_db
from dashboard.routers import api
from dashboard.security import security_headers_middleware, limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from fastapi.responses import JSONResponse
import os
import re

app = FastAPI(title="AIO Bot API", docs_url=None, redoc_url=None)

VERCEL_URL  = os.getenv("VERCEL_URL",  "http://localhost:3000")
VERCEL_TEAM = os.getenv("VERCEL_TEAM", "")   # optional: dein Vercel-Team/Username

# Erlaube localhost + alle *.vercel.app Domains dynamisch
_STATIC_ORIGINS = [
    "http://localhost:3000",
    "https://localhost:3000",
    VERCEL_URL,
]

def _is_allowed_origin(origin: str) -> bool:
    if origin in _STATIC_ORIGINS:
        return True
    # Alle *.vercel.app Subdomains erlauben
    if re.match(r"https://[a-zA-Z0-9\-]+(\.vercel\.app)$", origin):
        return True
    return False


class DynamicCORSMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        origin = request.headers.get("origin", "")
        response = await call_next(request)
        if _is_allowed_origin(origin):
            response.headers["Access-Control-Allow-Origin"]      = origin
            response.headers["Access-Control-Allow-Credentials"] = "false"
            response.headers["Access-Control-Allow-Methods"]     = "GET, POST, PATCH, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"]     = "X-API-Key, Content-Type"
        return response


# Preflight OPTIONS direkt beantworten
@app.options("/{rest:path}")
async def preflight(request: Request, rest: str):
    origin = request.headers.get("origin", "")
    if _is_allowed_origin(origin):
        return JSONResponse(
            status_code=204,
            content=None,
            headers={
                "Access-Control-Allow-Origin":  origin,
                "Access-Control-Allow-Methods": "GET, POST, PATCH, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "X-API-Key, Content-Type",
            },
        )
    return JSONResponse(status_code=403, content={"detail": "CORS not allowed"})


app.add_middleware(DynamicCORSMiddleware)
app.add_middleware(BaseHTTPMiddleware, dispatch=security_headers_middleware)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request, exc):
    return JSONResponse(status_code=429, content={"detail": "Zu viele Anfragen. Bitte warte kurz."})


@app.on_event("startup")
async def startup():
    await init_db()
    # Alle zuvor laufenden Bots beim Backend-Start wiederherstellen
    try:
        from bot_manager import restore_bots_from_db
        await restore_bots_from_db()
    except Exception as e:
        import logging
        logging.getLogger("startup").warning(f"restore_bots_from_db: {e}")


@app.get("/")
async def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url=VERCEL_URL)


@app.get("/health")
async def health():
    return {"status": "ok"}


app.include_router(api.router, prefix="/api", tags=["api"])
