from __future__ import annotations

import hashlib
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.llm_client import llm_client
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import log_audit, require_roles
from app.models.entities import (
    AgentExecution,
    AuditLog,
    Document,
    Organisation,
    SystemSetting,
    TaxCase,
    User,
)
from app.schemas.common import OrganisationRequest

router = APIRouter(prefix="/api/super-admin", tags=["Super Admin"])
settings = get_settings()


def _sqlite_db_path() -> Path | None:
    if "sqlite:///" in settings.DATABASE_URL:
        raw = settings.DATABASE_URL.split("sqlite:///", 1)[1]
        p = Path(raw)
        return p if p.exists() else None
    return None


def _dir_size_kb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return round(total / 1024, 1)


@router.get("/dashboard")
def super_admin_dashboard(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    db_path = _sqlite_db_path()
    db_size_kb = round(db_path.stat().st_size / 1024, 1) if db_path and db_path.exists() else 0.0
    backups = sorted(settings.BACKUP_DIR.glob("arthiqon_backup_*.db"), reverse=True)
    return {
        "stats": {
            "organisations": db.query(Organisation).count(),
            "total_users": db.query(User).count(),
            "total_cases": db.query(TaxCase).count(),
            "total_documents": db.query(Document).count(),
            "total_ai_runs": db.query(AgentExecution).count(),
            "audit_events": db.query(AuditLog).count(),
        },
        "system": {
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.APP_ENV,
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "database_engine": "PostgreSQL" if "postgres" in settings.DATABASE_URL else "SQLite (Development)",
            "database_size_kb": db_size_kb,
            "uploads_size_kb": _dir_size_kb(settings.UPLOAD_DIR),
            "backups_count": len(backups),
            "last_backup_at": datetime.fromtimestamp(backups[0].stat().st_mtime, tz=timezone.utc).isoformat() if backups else None,
            "ai_provider": llm_client.check_status(),
            "otp_simulation_mode": settings.OTP_SIMULATION_MODE,
            "email_provider": settings.EMAIL_PROVIDER,
            "payment_mode": settings.PAYMENT_MODE,
        },
    }


@router.get("/backups")
def list_backups(
    current_user: User = Depends(require_roles("super_admin")),
):
    items = []
    for f in sorted(settings.BACKUP_DIR.glob("arthiqon_backup_*.db"), reverse=True):
        stat = f.stat()
        items.append(
            {
                "filename": f.name,
                "size_kb": round(stat.st_size / 1024, 1),
                "created_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            }
        )
    return {"backups": items, "backup_dir": str(settings.BACKUP_DIR)}


@router.post("/backup", status_code=201)
def create_backup(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    db_path = _sqlite_db_path()
    if not db_path:
        raise HTTPException(
            status_code=400,
            detail="Automated snapshot backup supports local SQLite. Use pg_dump / managed snapshots for PostgreSQL.",
        )
    settings.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = settings.BACKUP_DIR / f"arthiqon_backup_{ts}.db"
    shutil.copy2(db_path, dest)
    sha = hashlib.sha256(dest.read_bytes()).hexdigest()[:16]
    size_kb = round(dest.stat().st_size / 1024, 1)
    log_audit(
        db,
        action="database_backup_created",
        entity_type="system",
        entity_id=dest.name,
        user=current_user,
        details={"filename": dest.name, "size_kb": size_kb, "sha256_prefix": sha},
    )
    db.commit()
    return {
        "filename": dest.name,
        "size_kb": size_kb,
        "sha256_prefix": sha,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/organisations")
def list_organisations(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(Organisation).all()
    return [
        {
            "id": o.id,
            "name": o.name,
            "code": o.code,
            "firm_registration_no": o.firm_registration_no,
            "gstin": o.gstin,
            "email": o.email,
            "phone": o.phone,
            "city": o.city,
            "state": o.state,
            "plan": o.plan,
            "status": o.status,
            "created_at": o.created_at.isoformat(),
        }
        for o in rows
    ]


@router.post("/organisations", status_code=201)
def create_organisation(
    payload: OrganisationRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    if db.query(Organisation).filter(Organisation.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Organisation code already exists.")
    o = Organisation(**payload.model_dump())
    db.add(o)
    log_audit(db, action="organisation_created", entity_type="organisation", user=current_user, details={"code": payload.code})
    db.commit()
    return {"id": o.id, "name": o.name, "code": o.code}


@router.get("/security")
def security_posture(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    failed_logins = db.query(AuditLog).filter(AuditLog.action == "login_failed").count()
    return {
        "controls": [
            {"name": "Password Hashing", "value": "PBKDF2-HMAC-SHA256 (200,000 iterations)", "status": "enabled"},
            {"name": "Backend RBAC Enforcement", "value": "6 roles, server-side permission checks", "status": "enabled"},
            {"name": "PAN Masking", "value": "Enabled across customer/staff portals", "status": "enabled"},
            {"name": "Immutable Audit Log", "value": "Read/filter APIs only (no edit/delete routes)", "status": "enabled"},
            {"name": "Upload Validation", "value": f"Allowlist extensions, {settings.MAX_UPLOAD_MB} MB limit, isolated dirs", "status": "enabled"},
            {"name": "Malware Scanning Hook", "value": "Integration point ready (configure ClamAV/cloud scanner)", "status": "pending_config"},
            {"name": "Rate Limiting", "value": f"{settings.RATE_LIMIT_REQUESTS_PER_MINUTE} req/min per IP", "status": "enabled"},
            {"name": "OTP Mode", "value": "Development Simulation" if settings.OTP_SIMULATION_MODE else "Live Provider", "status": "dev_mode" if settings.OTP_SIMULATION_MODE else "enabled"},
        ],
        "failed_login_events": failed_logins,
        "total_audit_records": db.query(AuditLog).count(),
        "total_settings": db.query(SystemSetting).count(),
    }
