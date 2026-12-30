from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.agents.orchestrator import execute_single_agent
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, log_audit, require_roles
from app.models.entities import (
    AgentExecution,
    CaseTimeline,
    Customer,
    Document,
    ExtractedData,
    FinancialTransaction,
    TaxCase,
    User,
)
from app.schemas.common import DocumentRenameRequest, ExtractionCorrectionRequest
from app.services.doc_processor import compute_sha256

router = APIRouter(prefix="/api/documents", tags=["Documents"])
settings = get_settings()


def _serialize_doc(db: Session, d: Document) -> dict:
    cust = db.query(Customer).filter(Customer.id == d.customer_id).first()
    cust_user = db.query(User).filter(User.id == cust.user_id).first() if cust else None
    tc = db.query(TaxCase).filter(TaxCase.id == d.case_id).first() if d.case_id else None
    ext = (
        db.query(ExtractedData)
        .filter(ExtractedData.document_id == d.id)
        .order_by(ExtractedData.created_at.desc())
        .first()
    )
    return {
        "id": d.id,
        "customer_id": d.customer_id,
        "customer_name": cust_user.full_name if cust_user else "Unknown",
        "case_id": d.case_id,
        "case_number": tc.case_number if tc else None,
        "original_filename": d.original_filename,
        "content_type": d.content_type,
        "file_size_bytes": d.file_size_bytes,
        "sha256_hash": d.sha256_hash[:16] if d.sha256_hash else "",
        "category": d.category,
        "assessment_year": d.assessment_year,
        "status": d.status,
        "processing_status": d.processing_status,
        "is_duplicate": d.is_duplicate,
        "duplicate_of_id": d.duplicate_of_id,
        "malware_scan_status": d.malware_scan_status,
        "version": d.version,
        "page_count": d.page_count,
        "error_message": d.error_message,
        "is_demo": d.is_demo,
        "created_at": d.created_at.isoformat(),
        "extraction": (
            {
                "id": ext.id,
                "detected_doc_type": ext.detected_doc_type,
                "summary": ext.summary,
                "fields": ext.fields,
                "missing_fields": ext.missing_fields,
                "source_references": ext.source_references,
                "confidence": ext.confidence,
                "engine_mode": ext.engine_mode,
                "is_verified": ext.is_verified,
                "reviewed_by_name": ext.reviewed_by_name,
            }
            if ext
            else None
        ),
    }


def _check_doc_access(db: Session, user: User, doc: Document) -> None:
    if user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == user.id).first()
        if not cust or doc.customer_id != cust.id:
            raise HTTPException(status_code=403, detail="Access denied to private document.")


@router.get("")
def list_documents(
    case_id: Optional[int] = None,
    category: str = "",
    status: str = "",
    duplicates_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Document)
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust:
            return []
        q = q.filter(Document.customer_id == cust.id)
    if case_id:
        q = q.filter(Document.case_id == case_id)
    if category:
        q = q.filter(Document.category == category)
    if status:
        q = q.filter(Document.status == status)
    if duplicates_only:
        q = q.filter(Document.is_duplicate == True)  # noqa: E712
    docs = q.order_by(Document.created_at.desc()).all()
    return [_serialize_doc(db, d) for d in docs]


@router.post("/upload", status_code=201)
async def upload_documents(
    files: List[UploadFile] = File(...),
    case_id: Optional[int] = Form(None),
    customer_id: Optional[int] = Form(None),
    category: str = Form("Other"),
    assessment_year: str = Form("AY 2026-27"),
    auto_process: bool = Form(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust:
            raise HTTPException(status_code=400, detail="Customer profile missing.")
        if case_id:
            tc = db.query(TaxCase).filter(TaxCase.id == case_id, TaxCase.customer_id == cust.id).first()
            if not tc:
                raise HTTPException(status_code=403, detail="Cannot upload to another customer's case.")
    else:
        if customer_id:
            cust = db.query(Customer).filter(Customer.id == customer_id).first()
        elif case_id:
            tc = db.query(TaxCase).filter(TaxCase.id == case_id).first()
            cust = db.query(Customer).filter(Customer.id == tc.customer_id).first() if tc else None
        else:
            cust = db.query(Customer).first()
        if not cust:
            raise HTTPException(status_code=400, detail="Customer not found for upload.")

    cust_dir = settings.UPLOAD_DIR / f"customer_{cust.id}"
    cust_dir.mkdir(parents=True, exist_ok=True)
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024

    uploaded = []
    for f in files:
        safe_name = Path(f.filename or "document.bin").name
        ext = Path(safe_name).suffix.lower()
        if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{ext}' not permitted. Allowed: {', '.join(sorted(settings.ALLOWED_UPLOAD_EXTENSIONS))}",
            )
        stored_name = f"{uuid.uuid4().hex}{ext}"
        dest = cust_dir / stored_name
        size = 0
        with open(dest, "wb") as out:
            while chunk := await f.read(65536):
                size += len(chunk)
                if size > max_bytes:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.")
                out.write(chunk)

        sha = compute_sha256(dest)
        dup = (
            db.query(Document)
            .filter(Document.sha256_hash == sha, Document.customer_id == cust.id)
            .first()
        )
        doc = Document(
            customer_id=cust.id,
            case_id=case_id,
            uploaded_by_id=current_user.id,
            original_filename=safe_name,
            stored_filename=stored_name,
            storage_path=str(dest),
            content_type=f.content_type or "application/octet-stream",
            file_size_bytes=size,
            sha256_hash=sha,
            category=category,
            assessment_year=assessment_year,
            status="uploaded",
            processing_status="pending",
            is_duplicate=dup is not None,
            duplicate_of_id=dup.id if dup else None,
        )
        db.add(doc)
        db.flush()
        log_audit(db, action="document_uploaded", entity_type="document", entity_id=str(doc.id), user=current_user, case_id=case_id, details={"filename": safe_name, "size": size, "duplicate": bool(dup)})
        if case_id:
            db.add(CaseTimeline(case_id=case_id, actor_name=current_user.full_name, actor_role=current_user.role, event_type="document_uploaded", message=f"Uploaded document '{safe_name}' ({category})."))
        db.commit()
        db.refresh(doc)

        if auto_process:
            try:
                execute_single_agent(
                    db,
                    "document_intelligence",
                    case_id=case_id,
                    document_id=doc.id,
                    triggered_by_name=current_user.full_name,
                    triggered_by_role=current_user.role,
                )
                if ext in (".csv", ".xlsx", ".xls") or "bank" in safe_name.lower() or category == "Bank Statement":
                    execute_single_agent(
                        db,
                        "financial_analysis",
                        case_id=case_id,
                        document_id=doc.id,
                        triggered_by_name=current_user.full_name,
                        triggered_by_role=current_user.role,
                    )
                db.refresh(doc)
            except Exception as exc:
                doc.processing_status = "failed"
                doc.error_message = str(exc)
                db.commit()

        uploaded.append(_serialize_doc(db, doc))

    return {"uploaded": uploaded, "count": len(uploaded)}


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    _check_doc_access(db, current_user, doc)
    p = Path(doc.storage_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Demo document record has no binary file on disk.")
    return FileResponse(path=str(p), filename=doc.original_filename, media_type=doc.content_type)


@router.get("/{doc_id}/preview")
def preview_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Serve document inline for authenticated image/PDF preview (never unrestricted public URL)."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    _check_doc_access(db, current_user, doc)
    p = Path(doc.storage_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Demo document record has no binary file on disk.")
    media = doc.content_type or "application/octet-stream"
    ext = p.suffix.lower()
    if ext == ".pdf":
        media = "application/pdf"
    elif ext in (".png",):
        media = "image/png"
    elif ext in (".jpg", ".jpeg"):
        media = "image/jpeg"
    elif ext == ".webp":
        media = "image/webp"
    elif ext in (".txt", ".csv", ".json"):
        media = "text/plain; charset=utf-8"
    return FileResponse(
        path=str(p),
        media_type=media,
        headers={"Content-Disposition": f'inline; filename="{Path(doc.original_filename).name}"'},
    )


@router.put("/{doc_id}")
def rename_document(
    doc_id: int,
    payload: DocumentRenameRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    _check_doc_access(db, current_user, doc)
    changes = {}
    if payload.original_filename:
        safe = Path(payload.original_filename.strip()).name
        if not safe:
            raise HTTPException(status_code=400, detail="Invalid filename.")
        changes["original_filename"] = {"from": doc.original_filename, "to": safe}
        doc.original_filename = safe
    if payload.category:
        changes["category"] = payload.category
        doc.category = payload.category
    if payload.assessment_year:
        changes["assessment_year"] = payload.assessment_year
        doc.assessment_year = payload.assessment_year
    if changes:
        log_audit(db, action="document_updated", entity_type="document", entity_id=str(doc.id), user=current_user, case_id=doc.case_id, details=changes)
        db.commit()
        db.refresh(doc)
    return _serialize_doc(db, doc)


@router.post("/{doc_id}/replace")
async def replace_document(
    doc_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    _check_doc_access(db, current_user, doc)
    if current_user.role == "customer" and doc.status == "verified":
        raise HTTPException(status_code=403, detail="Verified documents cannot be replaced by customer.")

    safe_name = Path(file.filename or doc.original_filename).name
    ext = Path(safe_name).suffix.lower()
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{ext}' not permitted.",
        )
    cust_dir = settings.UPLOAD_DIR / f"customer_{doc.customer_id}"
    cust_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = cust_dir / stored_name
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    size = 0
    with open(dest, "wb") as out:
        while chunk := await file.read(65536):
            size += len(chunk)
            if size > max_bytes:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.")
            out.write(chunk)

    old_path = Path(doc.storage_path)
    doc.original_filename = safe_name
    doc.stored_filename = stored_name
    doc.storage_path = str(dest)
    doc.content_type = file.content_type or "application/octet-stream"
    doc.file_size_bytes = size
    doc.sha256_hash = compute_sha256(dest)
    doc.version = (doc.version or 1) + 1
    doc.status = "uploaded"
    doc.processing_status = "pending"
    log_audit(db, action="document_replaced", entity_type="document", entity_id=str(doc.id), user=current_user, case_id=doc.case_id, details={"filename": safe_name, "version": doc.version})
    db.commit()
    if old_path.exists() and old_path != dest:
        old_path.unlink(missing_ok=True)
    try:
        execute_single_agent(
            db,
            "document_intelligence",
            case_id=doc.case_id,
            document_id=doc.id,
            triggered_by_name=current_user.full_name,
            triggered_by_role=current_user.role,
        )
    except Exception:
        pass
    db.refresh(doc)
    return _serialize_doc(db, doc)


@router.post("/{doc_id}/process")
def reprocess_document(
    doc_id: int,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    rec = execute_single_agent(
        db,
        "document_intelligence",
        case_id=doc.case_id,
        document_id=doc.id,
        triggered_by_name=current_user.full_name,
        triggered_by_role=current_user.role,
    )
    db.refresh(doc)
    return {"execution_status": rec.status, "document": _serialize_doc(db, doc)}


@router.put("/extractions/{extraction_id}")
def correct_extraction(
    extraction_id: int,
    payload: ExtractionCorrectionRequest,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    ext = db.query(ExtractedData).filter(ExtractedData.id == extraction_id).first()
    if not ext:
        raise HTTPException(status_code=404, detail="Extraction record not found.")
    ext.corrections = {"previous": ext.fields, "updated": payload.fields, "by": current_user.full_name}
    ext.fields = payload.fields
    if payload.summary is not None:
        ext.summary = payload.summary
    ext.is_verified = payload.is_verified
    ext.reviewed_by_name = current_user.full_name
    doc = db.query(Document).filter(Document.id == ext.document_id).first()
    if doc and payload.is_verified:
        doc.status = "verified"
    log_audit(db, action="extraction_corrected", entity_type="extracted_data", entity_id=str(ext.id), user=current_user, case_id=ext.case_id, details={"verified": payload.is_verified})
    db.commit()
    return {"id": ext.id, "is_verified": ext.is_verified, "fields": ext.fields}


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if current_user.role == "customer":
        _check_doc_access(db, current_user, doc)
        if doc.status == "verified":
            raise HTTPException(status_code=403, detail="Verified documents cannot be deleted by customer.")
    elif current_user.role not in ("admin", "super_admin"):
        raise HTTPException(status_code=403, detail="Insufficient permissions to delete document.")
    fname = doc.original_filename
    p = Path(doc.storage_path)
    if p.exists():
        p.unlink(missing_ok=True)
    db.query(ExtractedData).filter(ExtractedData.document_id == doc.id).delete()
    db.query(AgentExecution).filter(AgentExecution.document_id == doc.id).update({"document_id": None})
    db.query(FinancialTransaction).filter(FinancialTransaction.document_id == doc.id).update({"document_id": None})
    db.query(Document).filter(Document.duplicate_of_id == doc.id).update({"duplicate_of_id": None})
    db.delete(doc)
    log_audit(db, action="document_deleted", entity_type="document", entity_id=str(doc_id), user=current_user, details={"filename": fname})
    db.commit()
    return {"message": f"Document '{fname}' deleted."}
