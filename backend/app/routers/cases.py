from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, log_audit, mask_pan, require_roles
from app.models.entities import (
    ApprovalRecord,
    CaseNote,
    CaseTimeline,
    ChecklistTemplate,
    ClarificationRequest,
    Customer,
    Document,
    Employee,
    ExtractedData,
    Notification,
    TaxCase,
    User,
    Workpaper,
)
from app.schemas.common import (
    CaseCreateRequest,
    CaseUpdateRequest,
    ClarificationCreateRequest,
    ClarificationRespondRequest,
    NoteCreateRequest,
)

router = APIRouter(prefix="/api/cases", tags=["Cases"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _emp_name(db: Session, emp_id: Optional[int]) -> str:
    if not emp_id:
        return "Unassigned"
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        return "Unassigned"
    u = db.query(User).filter(User.id == emp.user_id).first()
    return u.full_name if u else "Unassigned"


def serialize_case(db: Session, c: TaxCase, include_details: bool = False) -> dict:
    cust = db.query(Customer).filter(Customer.id == c.customer_id).first()
    cust_user = db.query(User).filter(User.id == cust.user_id).first() if cust else None
    is_overdue = bool(
        c.due_date and c.due_date < utcnow() and c.status not in ("approved", "completed", "rejected")
    )
    doc_count = db.query(Document).filter(Document.case_id == c.id).count()
    data = {
        "id": c.id,
        "case_number": c.case_number,
        "customer_id": c.customer_id,
        "customer_name": cust_user.full_name if cust_user else "Unknown",
        "customer_email": cust_user.email if cust_user else "",
        "customer_pan_masked": mask_pan(cust.pan_number) if cust else "",
        "assigned_accountant_id": c.assigned_accountant_id,
        "assigned_accountant_name": _emp_name(db, c.assigned_accountant_id),
        "assigned_ca_id": c.assigned_ca_id,
        "assigned_ca_name": _emp_name(db, c.assigned_ca_id),
        "title": c.title,
        "service_type": c.service_type,
        "assessment_year": c.assessment_year,
        "status": c.status,
        "priority": c.priority,
        "progress_percent": c.progress_percent,
        "service_fee": c.service_fee,
        "due_date": c.due_date.isoformat() if c.due_date else None,
        "is_overdue": is_overdue,
        "description": c.description,
        "ai_summary": c.ai_summary,
        "documents_count": doc_count,
        "checklist": c.checklist or [],
        "filing_status": c.filing_status or "not_filed",
        "acknowledgement_no": c.acknowledgement_no or "",
        "filed_at": c.filed_at.isoformat() if c.filed_at else None,
        "refund_status": c.refund_status or "not_applicable",
        "refund_amount": c.refund_amount or 0.0,
        "sla_hours": c.sla_hours or 72,
        "sla_breached": bool(c.sla_breached),
        "is_demo": c.is_demo,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
    }
    if include_details:
        docs = db.query(Document).filter(Document.case_id == c.id).order_by(Document.created_at.desc()).all()
        ext_map = {}
        for e in db.query(ExtractedData).filter(ExtractedData.case_id == c.id).all():
            ext_map.setdefault(e.document_id, e)
        data["documents"] = [
            {
                "id": d.id,
                "original_filename": d.original_filename,
                "category": d.category,
                "status": d.status,
                "processing_status": d.processing_status,
                "file_size_bytes": d.file_size_bytes,
                "is_duplicate": d.is_duplicate,
                "page_count": d.page_count,
                "created_at": d.created_at.isoformat(),
                "extraction": (
                    {
                        "id": ext_map[d.id].id,
                        "detected_doc_type": ext_map[d.id].detected_doc_type,
                        "summary": ext_map[d.id].summary,
                        "fields": ext_map[d.id].fields,
                        "missing_fields": ext_map[d.id].missing_fields,
                        "confidence": ext_map[d.id].confidence,
                        "is_verified": ext_map[d.id].is_verified,
                        "source_references": ext_map[d.id].source_references,
                    }
                    if d.id in ext_map
                    else None
                ),
            }
            for d in docs
        ]
        data["timeline"] = [
            {
                "id": t.id,
                "actor_name": t.actor_name,
                "actor_role": t.actor_role,
                "event_type": t.event_type,
                "message": t.message,
                "created_at": t.created_at.isoformat(),
            }
            for t in db.query(CaseTimeline).filter(CaseTimeline.case_id == c.id).order_by(CaseTimeline.created_at.desc()).all()
        ]
        data["clarifications"] = [
            {
                "id": cl.id,
                "requested_by_name": cl.requested_by_name,
                "requested_by_role": cl.requested_by_role,
                "question": cl.question,
                "response": cl.response,
                "status": cl.status,
                "created_at": cl.created_at.isoformat(),
                "answered_at": cl.answered_at.isoformat() if cl.answered_at else None,
            }
            for cl in db.query(ClarificationRequest).filter(ClarificationRequest.case_id == c.id).order_by(ClarificationRequest.created_at.desc()).all()
        ]
        data["notes"] = [
            {
                "id": n.id,
                "author_name": n.author_name,
                "author_role": n.author_role,
                "content": n.content,
                "is_internal": n.is_internal,
                "created_at": n.created_at.isoformat(),
            }
            for n in db.query(CaseNote).filter(CaseNote.case_id == c.id).order_by(CaseNote.created_at.desc()).all()
        ]
        data["workpapers"] = [
            {
                "id": w.id,
                "title": w.title,
                "version": w.version,
                "status": w.status,
                "total_income": w.total_income,
                "gross_salary": w.gross_salary,
                "interest_income": w.interest_income,
                "rental_income": w.rental_income,
                "other_income": w.other_income,
                "deductions_80c_80d": w.deductions_80c_80d,
                "tds_claimed": w.tds_claimed,
                "estimated_tax_old": w.estimated_tax_old,
                "estimated_tax_new": w.estimated_tax_new,
                "recommended_regime": w.recommended_regime,
                "missing_items": w.missing_items,
                "summary": w.summary,
                "disclaimer": w.disclaimer,
                "prepared_by_name": w.prepared_by_name,
                "created_at": w.created_at.isoformat(),
            }
            for w in db.query(Workpaper).filter(Workpaper.case_id == c.id).order_by(Workpaper.version.desc()).all()
        ]
        data["approvals"] = [
            {
                "id": a.id,
                "reviewer_name": a.reviewer_name,
                "decision": a.decision,
                "comments": a.comments,
                "created_at": a.created_at.isoformat(),
            }
            for a in db.query(ApprovalRecord).filter(ApprovalRecord.case_id == c.id).order_by(ApprovalRecord.created_at.desc()).all()
        ]
    return data


@router.get("")
def list_cases(
    status: str = "",
    priority: str = "",
    search: str = "",
    assigned_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(TaxCase)
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust:
            return []
        q = q.filter(TaxCase.customer_id == cust.id)
    elif current_user.role == "accountant" and assigned_only:
        emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
        if emp:
            q = q.filter(TaxCase.assigned_accountant_id == emp.id)

    if status:
        q = q.filter(TaxCase.status == status)
    if priority:
        q = q.filter(TaxCase.priority == priority)
    cases = q.order_by(TaxCase.updated_at.desc()).all()
    items = [serialize_case(db, c) for c in cases]
    if search:
        s = search.lower()
        items = [
            x
            for x in items
            if s in x["case_number"].lower()
            or s in x["title"].lower()
            or s in x["customer_name"].lower()
            or s in x["service_type"].lower()
        ]
    return items


@router.post("", status_code=201)
def create_case(
    payload: CaseCreateRequest,
    current_user: User = Depends(require_roles("customer", "support", "admin")),
    db: Session = Depends(get_db),
):
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust:
            raise HTTPException(status_code=400, detail="Customer profile missing.")
    else:
        if not payload.customer_id:
            raise HTTPException(status_code=400, detail="customer_id is required.")
        cust = db.query(Customer).filter(Customer.id == payload.customer_id).first()
        if not cust:
            raise HTTPException(status_code=404, detail="Customer not found.")

    fee_map = {
        "ITR-1 Filing": 2499.0,
        "ITR-2 Capital Gains": 4999.0,
        "ITR-3 Business": 8999.0,
        "ITR-4 Presumptive": 3499.0,
        "TDS Reconciliation": 2999.0,
        "Tax Notice Response": 5999.0,
    }
    case_no = f"AQ-2026-{1001 + db.query(TaxCase).count()}"
    # Load dynamic checklist template from database if configured
    tpl = (
        db.query(ChecklistTemplate)
        .filter(
            ChecklistTemplate.service_type == payload.service_type,
            ChecklistTemplate.is_active == True,  # noqa: E712
        )
        .order_by(ChecklistTemplate.version.desc())
        .first()
    )
    dynamic_checklist = (
        [
            {"code": i.get("code", ""), "label": i.get("label", ""), "category": i.get("category", "Other"), "required": bool(i.get("required", False)), "done": False}
            for i in (tpl.items or [])
        ]
        if tpl
        else [
            {"label": "Verify PAN & Personal Details", "done": False},
            {"label": "Upload Required Financial Documents", "done": False},
            {"label": "Run AI Document & Financial Analysis", "done": False},
            {"label": "Accountant Verification & Workpaper", "done": False},
            {"label": "CA Partner Final Review & Approval", "done": False},
        ]
    )
    c = TaxCase(
        case_number=case_no,
        org_id=current_user.org_id,
        customer_id=cust.id,
        assigned_accountant_id=cust.assigned_accountant_id,
        title=payload.title,
        service_type=payload.service_type,
        assessment_year=payload.assessment_year,
        status="doc_pending",
        priority=payload.priority,
        progress_percent=15,
        service_fee=payload.service_fee if payload.service_fee is not None else fee_map.get(payload.service_type, 2999.0),
        due_date=utcnow() + timedelta(days=14),
        description=payload.description,
        checklist=dynamic_checklist,
    )
    db.add(c)
    db.flush()
    db.add(
        CaseTimeline(
            case_id=c.id,
            actor_name=current_user.full_name,
            actor_role=current_user.role,
            event_type="case_created",
            message=f"Created case {case_no} ({payload.service_type}, {payload.assessment_year}).",
        )
    )
    log_audit(db, action="case_created", entity_type="tax_case", entity_id=str(c.id), user=current_user, case_id=c.id, details={"case_number": case_no})
    db.commit()
    db.refresh(c)
    return serialize_case(db, c, include_details=True)


@router.get("/{case_id}")
def get_case_detail(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found.")
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust or c.customer_id != cust.id:
            raise HTTPException(status_code=403, detail="Access denied to another customer's case.")
    data = serialize_case(db, c, include_details=True)
    if current_user.role == "customer":
        data["notes"] = [n for n in data["notes"] if not n["is_internal"]]
    return data


@router.put("/{case_id}")
def update_case(
    case_id: int,
    payload: CaseUpdateRequest,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    c = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found.")
    # Prevent non-CA from directly marking approved
    if payload.status == "approved" and current_user.role not in ("ca", "super_admin"):
        raise HTTPException(status_code=403, detail="Only a Chartered Accountant (CA) can approve a case.")

    VALID_TRANSITIONS = {
        "submitted": {"doc_pending", "under_ai_processing", "in_progress", "clarification_needed", "on_hold", "escalated"},
        "doc_pending": {"submitted", "under_ai_processing", "in_progress", "clarification_needed", "on_hold", "escalated"},
        "under_ai_processing": {"doc_pending", "in_progress", "clarification_needed", "pending_ca_review", "on_hold", "escalated"},
        "in_progress": {"doc_pending", "under_ai_processing", "clarification_needed", "pending_ca_review", "on_hold", "escalated"},
        "clarification_needed": {"doc_pending", "in_progress", "under_ai_processing", "pending_ca_review", "on_hold", "escalated"},
        "pending_ca_review": {"in_progress", "changes_requested", "approved", "rejected", "clarification_needed", "escalated"},
        "changes_requested": {"doc_pending", "in_progress", "under_ai_processing", "pending_ca_review", "clarification_needed"},
        "approved": {"completed", "changes_requested"},
        "rejected": {"in_progress", "changes_requested", "completed"},
        "completed": {"completed"},
        "escalated": {"in_progress", "pending_ca_review", "clarification_needed", "on_hold", "resolved"},
        "on_hold": {"doc_pending", "in_progress", "clarification_needed", "escalated"},
    }
    if payload.status and payload.status != c.status:
        allowed = VALID_TRANSITIONS.get(c.status, set())
        if allowed and payload.status not in allowed:
            raise HTTPException(
                status_code=409,
                detail=f"Invalid case status transition from '{c.status}' to '{payload.status}'.",
            )

    changes = {}
    for field in ("title", "service_type", "status", "priority", "progress_percent", "assigned_accountant_id", "assigned_ca_id", "description", "checklist"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(c, field, val)
            changes[field] = val
    if payload.due_date:
        try:
            c.due_date = datetime.fromisoformat(payload.due_date.replace("Z", ""))
        except ValueError:
            pass

    if changes:
        db.add(
            CaseTimeline(
                case_id=c.id,
                actor_name=current_user.full_name,
                actor_role=current_user.role,
                event_type="case_updated",
                message=f"Updated case fields: {', '.join(changes.keys())}.",
                meta=changes,
            )
        )
        log_audit(db, action="case_updated", entity_type="tax_case", entity_id=str(c.id), user=current_user, case_id=c.id, details=changes)
    db.commit()
    db.refresh(c)
    return serialize_case(db, c, include_details=True)


@router.post("/{case_id}/submit-ca")
def submit_for_ca_review(
    case_id: int,
    current_user: User = Depends(require_roles("accountant", "admin")),
    db: Session = Depends(get_db),
):
    c = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found.")
    c.status = "pending_ca_review"
    c.progress_percent = max(c.progress_percent, 85)
    latest_wp = db.query(Workpaper).filter(Workpaper.case_id == c.id).order_by(Workpaper.version.desc()).first()
    if latest_wp:
        latest_wp.status = "ready_for_review"
    db.add(
        CaseTimeline(
            case_id=c.id,
            actor_name=current_user.full_name,
            actor_role=current_user.role,
            event_type="submitted_for_ca",
            message="Case and workpaper submitted for Chartered Accountant review and approval.",
        )
    )
    # Notify CAs
    for ca_u in db.query(User).filter(User.role == "ca", User.status == "active").all():
        db.add(
            Notification(
                user_id=ca_u.id,
                case_id=c.id,
                channel="in_app",
                title=f"Pending CA Review: {c.case_number}",
                message=f"{current_user.full_name} submitted {c.title} for your approval.",
                category="approval",
                delivery_status="delivered",
            )
        )
    log_audit(db, action="case_submitted_for_ca", entity_type="tax_case", entity_id=str(c.id), user=current_user, case_id=c.id)
    db.commit()
    return {"message": "Case submitted for CA review.", "status": c.status}


@router.post("/{case_id}/notes", status_code=201)
def add_note(
    case_id: int,
    payload: NoteCreateRequest,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    c = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found.")
    note = CaseNote(
        case_id=c.id,
        author_id=current_user.id,
        author_name=current_user.full_name,
        author_role=current_user.role,
        content=payload.content,
        is_internal=payload.is_internal,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"id": note.id, "content": note.content, "author_name": note.author_name, "created_at": note.created_at.isoformat()}


@router.post("/{case_id}/clarifications", status_code=201)
def request_clarification(
    case_id: int,
    payload: ClarificationCreateRequest,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    c = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found.")
    cl = ClarificationRequest(
        case_id=c.id,
        requested_by_name=current_user.full_name,
        requested_by_role=current_user.role,
        question=payload.question,
    )
    c.status = "clarification_needed"
    db.add(cl)
    cust = db.query(Customer).filter(Customer.id == c.customer_id).first()
    if cust:
        db.add(
            Notification(
                user_id=cust.user_id,
                case_id=c.id,
                channel="in_app",
                title=f"Clarification Requested — {c.case_number}",
                message=payload.question[:180],
                category="reminder",
                delivery_status="delivered",
            )
        )
    db.add(CaseTimeline(case_id=c.id, actor_name=current_user.full_name, actor_role=current_user.role, event_type="clarification_requested", message=f"Clarification requested: {payload.question[:120]}"))
    db.commit()
    db.refresh(cl)
    return {"id": cl.id, "question": cl.question, "status": cl.status}


@router.post("/{case_id}/clarifications/{clar_id}/respond")
def respond_clarification(
    case_id: int,
    clar_id: int,
    payload: ClarificationRespondRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cl = db.query(ClarificationRequest).filter(ClarificationRequest.id == clar_id, ClarificationRequest.case_id == case_id).first()
    if not cl:
        raise HTTPException(status_code=404, detail="Clarification not found.")
    c = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust or not c or c.customer_id != cust.id:
            raise HTTPException(status_code=403, detail="Access denied.")
    cl.response = payload.response
    cl.status = "answered"
    cl.answered_at = utcnow()
    if c and c.status == "clarification_needed":
        c.status = "in_progress"
    db.add(CaseTimeline(case_id=case_id, actor_name=current_user.full_name, actor_role=current_user.role, event_type="clarification_answered", message="Customer submitted clarification response."))
    db.commit()
    return {"id": cl.id, "status": cl.status, "response": cl.response}
