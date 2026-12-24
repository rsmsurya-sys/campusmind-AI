"""
CampusMind AI — Mahendra College of Engineering (MCE)
FastAPI Application Entry Point.

Local run (serves API + Frontend together on http://127.0.0.1:8000):
    uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
"""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database.db import (
    check_db_health,
    count_open_tickets,
    get_kb_category_summary,
    init_db,
    list_documents,
    utc_now_iso,
)
from app.models import HealthResponse
from app.routes import auth, chat, tickets, upload
from app.services.embedding_service import embedding_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.upload_path
    settings.data_path
    init_db()
    if settings.auto_seed_on_empty and embedding_service.count_chunks() == 0:
        try:
            from seed_knowledge_base import seed_knowledge_base

            count = seed_knowledge_base(skip_existing=True)
            logger.info("Auto-seeded %d sample MCE PDFs (%d chunks).", count, embedding_service.count_chunks())
        except Exception as exc:
            logger.warning("Auto-seed warning: %s", exc)
    logger.info("CampusMind AI (MCE) started in %s mode.", settings.app_env)
    logger.info(
        "Vector store: %s | Embedding: %s | LLM: %s",
        embedding_service.backend_mode,
        embedding_service.active_embedding_label,
        settings.llm_provider,
    )
    yield
    logger.info("CampusMind AI shutting down.")


settings = get_settings()

app = FastAPI(
    title="CampusMind AI API — Mahendra College of Engineering",
    description="Intelligent Agentic RAG-Based College Helpdesk Backend (English & Tamil)",
    version="1.0.0",
    lifespan=lifespan,
)

is_dev = settings.app_env.lower() == "development"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if is_dev else settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Admin-Key"],
)


@app.middleware("http")
async def security_and_timing_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if settings.app_env.lower() == "development" and (
        request.url.path.endswith((".html", ".js", ".css")) or request.url.path == "/"
    ):
        response.headers["Cache-Control"] = "no-store, must-revalidate"
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


# API routers
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(upload.router)
app.include_router(tickets.router)


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    svg_path = FRONTEND_DIR / "favicon.svg"
    if svg_path.exists():
        return FileResponse(svg_path, media_type="image/svg+xml")
    return Response(status_code=204)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    """Service health and knowledge-base readiness endpoint (CloudWatch / monitoring)."""
    db_ok = check_db_health()
    docs_count = len(list_documents()) if db_ok else 0
    open_tickets = count_open_tickets() if db_ok else 0
    chunks_count = 0
    try:
        chunks_count = embedding_service.count_chunks()
    except Exception as exc:
        logger.warning("ChromaDB health check warning: %s", exc)

    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        app_name=settings.app_name,
        environment=settings.app_env,
        database_ok=db_ok,
        documents_indexed=docs_count,
        chunks_indexed=chunks_count,
        open_tickets=open_tickets,
        embedding_model=embedding_service.active_embedding_label,
        llm_provider=settings.llm_provider,
        s3_enabled=settings.use_s3,
        timestamp=utc_now_iso(),
    )


@app.get("/kb/summary", tags=["Health"])
def kb_summary() -> dict:
    """Public non-PII summary of indexed document categories."""
    return {"categories": get_kb_category_summary()}


# Optional single-server local hosting: serve frontend static pages seamlessly
# On AWS S3 + CloudFront, static files are served directly from CloudFront.
if FRONTEND_DIR.exists():
    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/index.html", include_in_schema=False)
    def serve_index_html():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/admin.html", include_in_schema=False)
    def serve_admin_html():
        return FileResponse(FRONTEND_DIR / "admin.html")

    @app.get("/tickets.html", include_in_schema=False)
    def serve_tickets_html():
        return FileResponse(FRONTEND_DIR / "tickets.html")

    @app.get("/favicon.svg", include_in_schema=False)
    def serve_favicon_svg():
        return FileResponse(FRONTEND_DIR / "favicon.svg", media_type="image/svg+xml")

    if (FRONTEND_DIR / "css").exists():
        app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    if (FRONTEND_DIR / "js").exists():
        app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
else:
    @app.get("/", tags=["Health"])
    def root() -> dict:
        return {
            "app": settings.app_name,
            "college": "Mahendra College of Engineering (MCE)",
            "docs": "/docs",
            "health": "/health",
        }
