from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import mask_pan, require_roles
from app.models.entities import Customer, SupportQuery, TaxCase, User
from app.schemas.common import SupportQueryUpdateRequest

router = APIRouter(prefix="/api/support", tags=["Support Desk"])


@router.get("/dashboard")
def support_dashboard(
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db),
):
    queries = db.query(SupportQuery).all()
    cases = db.query(TaxCase).all()
    customers = db.query(Customer).count()
    return {
        "stats": {
            "open_queries": sum(1 for q in queries if q.status == "open"),
            "escalated_queries": sum(1 for q in queries if q.status == "escalated" or q.needs_human),
            "resolved_queries": sum(1 for q in queries if q.status == "resolved"),
            "total_customers": customers,
            "pending_doc_cases": sum(1 for c in cases if c.status == "doc_pending"),
            "active_cases": sum(1 for c in cases if c.status not in ("approved", "completed")),
        },
        "recent_queries": [
            {
                "id": q.id,
                "ticket_number": q.ticket_number,
                "subject": q.subject,
                "detected_intent": q.detected_intent,
                "priority": q.priority,
                "status": q.status,
                "needs_human": q.needs_human,
                "created_at": q.created_at.isoformat(),
            }
            for q in sorted(queries, key=lambda x: x.created_at, reverse=True)[:8]
        ],
    }


@router.get("/queries")
def list_all_queries(
    status: str = "",
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(SupportQuery)
    if status:
        q = q.filter(SupportQuery.status == status)
    rows = q.order_by(SupportQuery.created_at.desc()).all()
    out = []
    for item in rows:
        cust = db.query(Customer).filter(Customer.id == item.customer_id).first()
        u = db.query(User).filter(User.id == cust.user_id).first() if cust else None
        out.append(
            {
                "id": item.id,
                "ticket_number": item.ticket_number,
                "customer_id": item.customer_id,
                "customer_name": u.full_name if u else "Customer",
                "customer_email": u.email if u else "",
                "case_id": item.case_id,
                "subject": item.subject,
                "message": item.message,
                "category": item.category,
                "detected_intent": item.detected_intent,
                "priority": item.priority,
                "status": item.status,
                "ai_response": item.ai_response,
                "human_response": item.human_response,
                "assigned_to_name": item.assigned_to_name,
                "needs_human": item.needs_human,
                "created_at": item.created_at.isoformat(),
            }
        )
    return out


@router.put("/queries/{query_id}")
def update_query(
    query_id: int,
    payload: SupportQueryUpdateRequest,
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db),
):
    item = db.query(SupportQuery).filter(SupportQuery.id == query_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Support query not found.")
    if payload.status is not None:
        item.status = payload.status
    if payload.priority is not None:
        item.priority = payload.priority
    if payload.human_response is not None:
        item.human_response = payload.human_response
    if payload.assigned_to_name is not None:
        item.assigned_to_name = payload.assigned_to_name
    else:
        item.assigned_to_name = current_user.full_name
    db.commit()
    return {"id": item.id, "status": item.status, "human_response": item.human_response}


@router.get("/customers")
def support_list_customers(
    current_user: User = Depends(require_roles("support", "accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(Customer).order_by(Customer.created_at.desc()).all()
    out = []
    for c in rows:
        u = db.query(User).filter(User.id == c.user_id).first()
        case_cnt = db.query(TaxCase).filter(TaxCase.customer_id == c.id).count()
        out.append(
            {
                "id": c.id,
                "user_id": c.user_id,
                "customer_code": c.customer_code,
                "full_name": u.full_name if u else "",
                "email": u.email if u else "",
                "phone": u.phone if u else "",
                "pan_masked": mask_pan(c.pan_number),
                "taxpayer_type": c.taxpayer_type,
                "city": c.city,
                "state": c.state,
                "status": c.status,
                "cases_count": case_cnt,
            }
        )
    return out
