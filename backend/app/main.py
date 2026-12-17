"""SignalHunt FastAPI Application Entrypoint."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_v1_router
from app.core.config import get_settings
from app.core.database import check_database_health
from app.core.logging import configure_logging
from app.core.redis_client import check_redis_health

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield


app = FastAPI(
    title="SignalHunt API",
    description="Evidence-backed global market intelligence and opportunity discovery platform.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next) -> Response:
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/health", tags=["Health"])
def health() -> dict:
    """Liveness probe: verifies the FastAPI process is serving HTTP requests."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "ai_provider": settings.ai_provider,
    }


@app.get("/ready", tags=["Health"])
def ready() -> JSONResponse:
    """Readiness probe: checks PostgreSQL and Redis dependency connectivity."""
    db_ok, db_detail = check_database_health()
    redis_ok, redis_detail = check_redis_health()
    payload = {
        "status": "ready" if db_ok else "not_ready",
        "dependencies": {
            "database": {"ok": db_ok, "detail": db_detail},
            "redis": {"ok": redis_ok, "detail": redis_detail, "optional_in_dev": settings.app_env == "development"},
        },
    }
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)


app.include_router(api_v1_router, prefix=settings.api_prefix)
