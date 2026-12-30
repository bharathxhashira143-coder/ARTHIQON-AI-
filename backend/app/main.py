from __future__ import annotations

import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.routers import (
    admin,
    ai,
    auth,
    ca,
    cases,
    chat,
    customer,
    documents,
    financial,
    operations,
    super_admin,
    support,
)
from app.services.seed import seed_database

settings = get_settings()

# In-memory sliding window rate limiter (per client IP)
_RATE_BUCKETS: dict[str, deque] = defaultdict(deque)


def _ensure_sqlite_columns() -> None:
    """Safely add new columns to existing SQLite tables (idempotent lightweight migration)."""
    if "sqlite" not in settings.DATABASE_URL:
        return
    migrations = {
        "tax_cases": [
            ("filing_status", "VARCHAR(30) DEFAULT 'not_filed'"),
            ("acknowledgement_no", "VARCHAR(60) DEFAULT ''"),
            ("filed_at", "DATETIME"),
            ("refund_status", "VARCHAR(30) DEFAULT 'not_applicable'"),
            ("refund_amount", "FLOAT DEFAULT 0.0"),
            ("sla_hours", "INTEGER DEFAULT 72"),
            ("sla_breached", "BOOLEAN DEFAULT 0"),
        ],
        "financial_transactions": [
            ("clarification_status", "VARCHAR(20) DEFAULT 'none'"),
            ("clarification_question", "TEXT DEFAULT ''"),
            ("customer_explanation", "TEXT DEFAULT ''"),
        ],
    }
    insp = inspect(engine)
    with engine.begin() as conn:
        for table_name, cols in migrations.items():
            if not insp.has_table(table_name):
                continue
            existing = {c["name"] for c in insp.get_columns(table_name)}
            for col_name, col_def in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ARTHIQON AI API",
    description="Intelligent Financial Operations & AI Practice Automation Platform",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    # Skip rate limit for health checks
    if request.url.path != "/api/health":
        ip = request.client.host if request.client else "local"
        now = time.time()
        bucket = _RATE_BUCKETS[ip]
        while bucket and bucket[0] < now - 60:
            bucket.popleft()
        if len(bucket) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please retry in a moment."},
            )
        bucket.append(now)

    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# Register Routers
app.include_router(auth.router)
app.include_router(customer.router)
app.include_router(support.router)
app.include_router(cases.router)
app.include_router(documents.router)
app.include_router(financial.router)
app.include_router(ca.router)
app.include_router(ai.router)
app.include_router(chat.router)
app.include_router(operations.router)
app.include_router(admin.router)
app.include_router(super_admin.router)


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "database": "postgresql" if "postgres" in settings.DATABASE_URL else "sqlite",
    }
