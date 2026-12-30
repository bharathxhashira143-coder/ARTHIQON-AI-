from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, log_audit, require_roles
from app.models.entities import (
    CaseTimeline,
    ChecklistTemplate,
    Customer,
    Document,
    ExceptionTask,
    FinancialTransaction,
    KnowledgeBaseArticle,
    Notification,
    TaxCase,
    TaxChallan,
    User,
)

router = APIRouter(prefix="/api/operations", tags=["Operations & Client Modules"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class ChecklistCreateRequest(BaseModel):
    service_type: str = Field(..., min_length=2, max_length=100)
    assessment_year: str = Field(default="AY 2026-27")
    items: List[Dict[str, Any]] = Field(default_factory=list)
    is_active: bool = True


class ChallanCreateRequest(BaseModel):
    customer_id: Optional[int] = None
    case_id: Optional[int] = None
    challan_type: str = Field(default="Self-Assessment Tax")
    assessment_year: str = Field(default="AY 2026-27")
    bsr_code: str = Field(default="")
    cin_number: str = Field(default="")
    amount: float = Field(..., gt=0)
    status: str = Field(default="pending")
    paid_date: str = Field(default="")
    notes: str = Field(default="")


class ChallanUpdateRequest(BaseModel):
    status: Optional[str] = None
    bsr_code: Optional[str] = None
    cin_number: Optional[str] = None
    paid_date: Optional[str] = None
    notes: Optional[str] = None


class KBArticleRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(default="general")
    content: str = Field(..., min_length=10)
    tags: List[str] = Field(default_factory=list)
    is_approved: bool = True


class ExceptionCreateRequest(BaseModel):
    exception_type: str = Field(default="manual_review")
    severity: str = Field(default="medium")
    title: str = Field(..., min_length=3, max_length=200)
    reason: str = Field(default="")
    source_entity: str = Field(default="")
    source_id: str = Field(default="")
    case_id: Optional[int] = None
    customer_id: Optional[int] = None


class ExceptionUpdateRequest(BaseModel):
    status: Optional[str] = None
    assigned_to_name: Optional[str] = None
    resolution_notes: Optional[str] = None


class FilingMilestoneRequest(BaseModel):
    filing_status: Optional[str] = None  # not_filed, ready_to_file, filed_assisted, e_verified, processed
    acknowledgement_no: Optional[str] = None
    refund_status: Optional[str] = None  # not_applicable, pending, issued, adjusted
    refund_amount: Optional[float] = None


class TxnClarificationAskRequest(BaseModel):
    question: str = Field(..., min_length=4)


class TxnClarificationRespondRequest(BaseModel):
    explanation: str = Field(..., min_length=2)


# ---------------------------------------------------------------------------
# 1. Dynamic Document Checklists & Missing-Document Report
# ---------------------------------------------------------------------------
@router.get("/checklists")
def list_checklists(
    service_type: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ChecklistTemplate)
    if service_type:
        q = q.filter(ChecklistTemplate.service_type == service_type)
    rows = q.order_by(ChecklistTemplate.service_type.asc(), ChecklistTemplate.version.desc()).all()
    return [
        {
            "id": r.id,
            "service_type": r.service_type,
            "assessment_year": r.assessment_year,
            "version": r.version,
            "items": r.items or [],
            "is_active": r.is_active,
            "updated_by_name": r.updated_by_name,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/checklists", status_code=201)
def create_or_version_checklist(
    payload: ChecklistCreateRequest,
    current_user: User = Depends(require_roles("admin", "operations_manager", "ca", "super_admin")),
    db: Session = Depends(get_db),
):
    latest = (
        db.query(ChecklistTemplate)
        .filter(
            ChecklistTemplate.service_type == payload.service_type,
            ChecklistTemplate.assessment_year == payload.assessment_year,
        )
        .order_by(ChecklistTemplate.version.desc())
        .first()
    )
    next_ver = (latest.version + 1) if latest else 1
    row = ChecklistTemplate(
        service_type=payload.service_type,
        assessment_year=payload.assessment_year,
        version=next_ver,
        items=payload.items,
        is_active=payload.is_active,
        updated_by_name=current_user.full_name,
    )
    db.add(row)
    log_audit(
        db,
        action="checklist_template_saved",
        entity_type="checklist_template",
        user=current_user,
        details={"service_type": payload.service_type, "version": next_ver},
    )
    db.commit()
    db.refresh(row)
    return {"id": row.id, "service_type": row.service_type, "version": row.version, "items": row.items}


@router.get("/cases/{case_id}/missing-documents")
def missing_documents_report(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tc = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not tc:
        raise HTTPException(status_code=404, detail="Case not found.")
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust or tc.customer_id != cust.id:
            raise HTTPException(status_code=403, detail="Access denied.")

    tpl = (
        db.query(ChecklistTemplate)
        .filter(
            ChecklistTemplate.service_type == tc.service_type,
            ChecklistTemplate.is_active == True,  # noqa: E712
        )
        .order_by(ChecklistTemplate.version.desc())
        .first()
    )
    docs = db.query(Document).filter(Document.case_id == tc.id).all()
    uploaded_cats = {d.category.strip().lower() for d in docs}

    evaluated = []
    missing_required = []
    for item in (tpl.items if tpl else []):
        cat = str(item.get("category", "")).strip()
        present = cat.lower() in uploaded_cats
        entry = {**item, "received": present}
        evaluated.append(entry)
        if item.get("required") and not present:
            missing_required.append(entry)

    return {
        "case_id": tc.id,
        "case_number": tc.case_number,
        "service_type": tc.service_type,
        "checklist_version": tpl.version if tpl else None,
        "total_items": len(evaluated),
        "received_count": sum(1 for e in evaluated if e["received"]),
        "missing_required_count": len(missing_required),
        "is_complete": len(missing_required) == 0,
        "items": evaluated,
        "missing_required": missing_required,
    }


# ---------------------------------------------------------------------------
# 2. Government Tax Challans (Strictly Separate From Firm Service Fees)
# ---------------------------------------------------------------------------
@router.get("/challans")
def list_challans(
    case_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(TaxChallan)
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust:
            return []
        q = q.filter(TaxChallan.customer_id == cust.id)
    elif customer_id:
        q = q.filter(TaxChallan.customer_id == customer_id)
    if case_id:
        q = q.filter(TaxChallan.case_id == case_id)
    rows = q.order_by(TaxChallan.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "customer_id": r.customer_id,
            "case_id": r.case_id,
            "challan_type": r.challan_type,
            "assessment_year": r.assessment_year,
            "bsr_code": r.bsr_code,
            "cin_number": r.cin_number,
            "amount": r.amount,
            "status": r.status,
            "paid_date": r.paid_date,
            "notes": r.notes,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/challans", status_code=201)
def create_challan(
    payload: ChallanCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust:
            raise HTTPException(status_code=400, detail="Customer profile missing.")
        cust_id = cust.id
    else:
        if not payload.customer_id:
            if payload.case_id:
                tc = db.query(TaxCase).filter(TaxCase.id == payload.case_id).first()
                cust_id = tc.customer_id if tc else None
            else:
                cust_id = None
        else:
            cust_id = payload.customer_id
        if not cust_id:
            raise HTTPException(status_code=400, detail="customer_id or valid case_id is required.")

    ch = TaxChallan(
        customer_id=cust_id,
        case_id=payload.case_id,
        challan_type=payload.challan_type,
        assessment_year=payload.assessment_year,
        bsr_code=payload.bsr_code.strip(),
        cin_number=payload.cin_number.strip(),
        amount=payload.amount,
        status=payload.status,
        paid_date=payload.paid_date,
        notes=payload.notes,
    )
    db.add(ch)
    log_audit(db, action="tax_challan_recorded", entity_type="tax_challan", user=current_user, case_id=payload.case_id, details={"amount": payload.amount, "type": payload.challan_type})
    db.commit()
    db.refresh(ch)
    return {"id": ch.id, "challan_type": ch.challan_type, "amount": ch.amount, "status": ch.status}


@router.put("/challans/{challan_id}")
def update_challan(
    challan_id: int,
    payload: ChallanUpdateRequest,
    current_user: User = Depends(require_roles("accountant", "ca", "admin", "operations_manager")),
    db: Session = Depends(get_db),
):
    ch = db.query(TaxChallan).filter(TaxChallan.id == challan_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Tax challan not found.")
    for field in ("status", "bsr_code", "cin_number", "paid_date", "notes"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(ch, field, val)
    log_audit(db, action="tax_challan_updated", entity_type="tax_challan", entity_id=str(ch.id), user=current_user, case_id=ch.case_id, details={"status": ch.status})
    db.commit()
    return {"id": ch.id, "status": ch.status, "bsr_code": ch.bsr_code, "cin_number": ch.cin_number}


# ---------------------------------------------------------------------------
# 3. Grounded Firm-Approved Knowledge Base (RAG / FAQ Store)
# ---------------------------------------------------------------------------
@router.get("/kb")
def list_kb_articles(
    search: str = "",
    category: str = "",
    approved_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(KnowledgeBaseArticle)
    if current_user.role == "customer" or approved_only:
        q = q.filter(KnowledgeBaseArticle.is_approved == True)  # noqa: E712
    if category:
        q = q.filter(KnowledgeBaseArticle.category == category)
    rows = q.order_by(KnowledgeBaseArticle.updated_at.desc()).all()
    if search:
        s = search.lower()
        rows = [r for r in rows if s in r.title.lower() or s in r.content.lower() or s in " ".join(r.tags or []).lower()]
    return [
        {
            "id": r.id,
            "title": r.title,
            "category": r.category,
            "content": r.content,
            "tags": r.tags or [],
            "version": r.version,
            "is_approved": r.is_approved,
            "updated_by_name": r.updated_by_name,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/kb", status_code=201)
def create_kb_article(
    payload: KBArticleRequest,
    current_user: User = Depends(require_roles("admin", "support", "operations_manager", "ca", "super_admin")),
    db: Session = Depends(get_db),
):
    art = KnowledgeBaseArticle(
        title=payload.title.strip(),
        category=payload.category,
        content=payload.content.strip(),
        tags=payload.tags,
        is_approved=payload.is_approved if current_user.role in ("admin", "ca", "super_admin") else False,
        updated_by_name=current_user.full_name,
    )
    db.add(art)
    log_audit(db, action="kb_article_created", entity_type="knowledge_base", user=current_user, details={"title": art.title})
    db.commit()
    db.refresh(art)
    return {"id": art.id, "title": art.title, "is_approved": art.is_approved}


@router.put("/kb/{article_id}")
def update_kb_article(
    article_id: int,
    payload: KBArticleRequest,
    current_user: User = Depends(require_roles("admin", "ca", "operations_manager", "super_admin")),
    db: Session = Depends(get_db),
):
    art = db.query(KnowledgeBaseArticle).filter(KnowledgeBaseArticle.id == article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found.")
    art.title = payload.title.strip()
    art.category = payload.category
    art.content = payload.content.strip()
    art.tags = payload.tags
    art.is_approved = payload.is_approved
    art.version = (art.version or 1) + 1
    art.updated_by_name = current_user.full_name
    log_audit(db, action="kb_article_updated", entity_type="knowledge_base", entity_id=str(art.id), user=current_user)
    db.commit()
    return {"id": art.id, "version": art.version, "is_approved": art.is_approved}


@router.delete("/kb/{article_id}")
def delete_kb_article(
    article_id: int,
    current_user: User = Depends(require_roles("admin", "super_admin")),
    db: Session = Depends(get_db),
):
    art = db.query(KnowledgeBaseArticle).filter(KnowledgeBaseArticle.id == article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found.")
    db.delete(art)
    db.commit()
    return {"message": "Article deleted."}


# ---------------------------------------------------------------------------
# 4. Human Exception & Escalation Queue
# ---------------------------------------------------------------------------
@router.get("/exceptions")
def list_exceptions(
    status: str = "",
    severity: str = "",
    exception_type: str = "",
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "admin", "auditor", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(ExceptionTask)
    if status:
        q = q.filter(ExceptionTask.status == status)
    if severity:
        q = q.filter(ExceptionTask.severity == severity)
    if exception_type:
        q = q.filter(ExceptionTask.exception_type == exception_type)
    rows = q.order_by(ExceptionTask.created_at.desc()).limit(200).all()
    return [
        {
            "id": r.id,
            "exception_type": r.exception_type,
            "severity": r.severity,
            "status": r.status,
            "title": r.title,
            "reason": r.reason,
            "source_entity": r.source_entity,
            "source_id": r.source_id,
            "case_id": r.case_id,
            "customer_id": r.customer_id,
            "assigned_to_name": r.assigned_to_name,
            "resolution_notes": r.resolution_notes,
            "created_at": r.created_at.isoformat(),
            "resolved_at": r.resolved_at.isoformat() if r.resolved_at else None,
        }
        for r in rows
    ]


@router.post("/exceptions", status_code=201)
def create_exception(
    payload: ExceptionCreateRequest,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "admin")),
    db: Session = Depends(get_db),
):
    ex = ExceptionTask(**payload.model_dump(), status="open")
    db.add(ex)
    log_audit(db, action="exception_created", entity_type="exception_task", user=current_user, case_id=payload.case_id, details={"type": payload.exception_type, "severity": payload.severity})
    db.commit()
    db.refresh(ex)
    return {"id": ex.id, "status": ex.status, "title": ex.title}


@router.put("/exceptions/{exc_id}")
def update_exception(
    exc_id: int,
    payload: ExceptionUpdateRequest,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "admin")),
    db: Session = Depends(get_db),
):
    ex = db.query(ExceptionTask).filter(ExceptionTask.id == exc_id).first()
    if not ex:
        raise HTTPException(status_code=404, detail="Exception task not found.")
    if payload.status:
        ex.status = payload.status
        if payload.status == "resolved":
            ex.resolved_at = utcnow()
    if payload.assigned_to_name is not None:
        ex.assigned_to_name = payload.assigned_to_name
    if payload.resolution_notes is not None:
        ex.resolution_notes = payload.resolution_notes
    log_audit(db, action="exception_updated", entity_type="exception_task", entity_id=str(ex.id), user=current_user, case_id=ex.case_id, details={"status": ex.status})
    db.commit()
    return {"id": ex.id, "status": ex.status, "assigned_to_name": ex.assigned_to_name}


# ---------------------------------------------------------------------------
# 5. Filing Milestones, Acknowledgement & Refund Status
# ---------------------------------------------------------------------------
@router.put("/cases/{case_id}/filing-milestone")
def update_filing_milestone(
    case_id: int,
    payload: FilingMilestoneRequest,
    current_user: User = Depends(require_roles("ca", "admin", "operations_manager")),
    db: Session = Depends(get_db),
):
    tc = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not tc:
        raise HTTPException(status_code=404, detail="Case not found.")
    if payload.filing_status in ("filed_assisted", "e_verified", "processed") and tc.status not in ("approved", "completed"):
        raise HTTPException(status_code=409, detail="CA approval is required before recording a filing milestone.")
    if payload.filing_status is not None:
        tc.filing_status = payload.filing_status
        if payload.filing_status in ("filed_assisted", "e_verified", "processed") and not tc.filed_at:
            tc.filed_at = utcnow()
    if payload.acknowledgement_no is not None:
        tc.acknowledgement_no = payload.acknowledgement_no.strip()
    if payload.refund_status is not None:
        tc.refund_status = payload.refund_status
    if payload.refund_amount is not None:
        tc.refund_amount = payload.refund_amount

    db.add(
        CaseTimeline(
            case_id=tc.id,
            actor_name=current_user.full_name,
            actor_role=current_user.role,
            event_type="filing_milestone_updated",
            message=f"Filing status: {tc.filing_status}, Ack: {tc.acknowledgement_no or '—'}, Refund: {tc.refund_status}.",
        )
    )
    log_audit(db, action="filing_milestone_updated", entity_type="tax_case", entity_id=str(tc.id), user=current_user, case_id=tc.id, details=payload.model_dump(exclude_none=True))
    db.commit()
    return {
        "case_id": tc.id,
        "filing_status": tc.filing_status,
        "acknowledgement_no": tc.acknowledgement_no,
        "refund_status": tc.refund_status,
        "refund_amount": tc.refund_amount,
    }


# ---------------------------------------------------------------------------
# 6. Transaction-Level Customer Clarifications
# ---------------------------------------------------------------------------
@router.post("/transactions/{txn_id}/request-clarification")
def ask_txn_clarification(
    txn_id: int,
    payload: TxnClarificationAskRequest,
    current_user: User = Depends(require_roles("accountant", "ca", "admin", "operations_manager")),
    db: Session = Depends(get_db),
):
    txn = db.query(FinancialTransaction).filter(FinancialTransaction.id == txn_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    txn.clarification_status = "requested"
    txn.clarification_question = payload.question.strip()
    cust = db.query(Customer).filter(Customer.id == txn.customer_id).first()
    if cust:
        db.add(
            Notification(
                user_id=cust.user_id,
                case_id=txn.case_id,
                channel="in_app",
                title=f"Clarification needed on transaction ({txn.txn_date})",
                message=f"₹{txn.amount:,.2f} — {txn.description[:60]}: {payload.question[:120]}",
                category="reminder",
                delivery_status="delivered",
            )
        )
    log_audit(db, action="txn_clarification_requested", entity_type="financial_transaction", entity_id=str(txn.id), user=current_user, case_id=txn.case_id)
    db.commit()
    return {"id": txn.id, "clarification_status": txn.clarification_status}


@router.get("/transactions/my-clarifications")
def list_my_txn_clarifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(FinancialTransaction).filter(FinancialTransaction.clarification_status != "none")
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust:
            return []
        q = q.filter(FinancialTransaction.customer_id == cust.id)
    rows = q.order_by(FinancialTransaction.txn_date.desc()).all()
    return [
        {
            "id": t.id,
            "case_id": t.case_id,
            "txn_date": t.txn_date,
            "description": t.description,
            "amount": t.amount,
            "txn_type": t.txn_type,
            "category": t.category,
            "clarification_status": t.clarification_status,
            "clarification_question": t.clarification_question,
            "customer_explanation": t.customer_explanation,
        }
        for t in rows
    ]


@router.post("/transactions/{txn_id}/respond-clarification")
def respond_txn_clarification(
    txn_id: int,
    payload: TxnClarificationRespondRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    txn = db.query(FinancialTransaction).filter(FinancialTransaction.id == txn_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    if current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        if not cust or txn.customer_id != cust.id:
            raise HTTPException(status_code=403, detail="Access denied.")
    txn.customer_explanation = payload.explanation.strip()
    txn.clarification_status = "answered"
    log_audit(db, action="txn_clarification_answered", entity_type="financial_transaction", entity_id=str(txn.id), user=current_user, case_id=txn.case_id)
    db.commit()
    return {"id": txn.id, "clarification_status": txn.clarification_status, "customer_explanation": txn.customer_explanation}
