from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import log_audit, require_roles
from app.models.entities import (
    ApprovalRecord,
    CaseTimeline,
    Customer,
    Notification,
    TaxCase,
    User,
    Workpaper,
)
from app.routers.cases import serialize_case
from app.schemas.common import CADecisionRequest

router = APIRouter(prefix="/api/ca", tags=["CA Review & Approval"])


@router.get("/dashboard")
def ca_dashboard(
    current_user: User = Depends(require_roles("ca", "admin")),
    db: Session = Depends(get_db),
):
    pending = db.query(TaxCase).filter(TaxCase.status == "pending_ca_review").all()
    changes = db.query(TaxCase).filter(TaxCase.status == "changes_requested").count()
    approved = db.query(TaxCase).filter(TaxCase.status.in_(["approved", "completed"])).count()
    approvals = db.query(ApprovalRecord).order_by(ApprovalRecord.created_at.desc()).limit(10).all()
    return {
        "stats": {
            "pending_approvals": len(pending),
            "changes_requested": changes,
            "approved_cases": approved,
            "total_decisions": db.query(ApprovalRecord).count(),
        },
        "pending_queue": [serialize_case(db, c) for c in pending],
        "recent_decisions": [
            {
                "id": a.id,
                "case_id": a.case_id,
                "reviewer_name": a.reviewer_name,
                "decision": a.decision,
                "comments": a.comments,
                "created_at": a.created_at.isoformat(),
            }
            for a in approvals
        ],
    }


@router.get("/reviews")
def list_ca_reviews(
    status: str = "pending_ca_review",
    current_user: User = Depends(require_roles("ca", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(TaxCase)
    if status != "all":
        q = q.filter(TaxCase.status == status)
    return [serialize_case(db, c) for c in q.order_by(TaxCase.updated_at.desc()).all()]


@router.post("/reviews/{case_id}/decision")
def ca_decision(
    case_id: int,
    payload: CADecisionRequest,
    current_user: User = Depends(require_roles("ca")),
    db: Session = Depends(get_db),
):
    if payload.decision not in ("approved", "rejected", "returned_for_correction"):
        raise HTTPException(status_code=400, detail="Decision must be approved, rejected, or returned_for_correction.")

    c = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found.")

    status_map = {
        "approved": ("approved", 100),
        "rejected": ("rejected", c.progress_percent),
        "returned_for_correction": ("changes_requested", 60),
    }
    new_status, new_prog = status_map[payload.decision]
    c.status = new_status
    c.progress_percent = new_prog

    wp = None
    if payload.workpaper_id:
        wp = db.query(Workpaper).filter(Workpaper.id == payload.workpaper_id).first()
    else:
        wp = db.query(Workpaper).filter(Workpaper.case_id == c.id).order_by(Workpaper.version.desc()).first()
    if wp:
        wp.status = "approved" if payload.decision == "approved" else "revision_requested"

    rec = ApprovalRecord(
        case_id=c.id,
        workpaper_id=wp.id if wp else None,
        reviewer_id=current_user.id,
        reviewer_name=current_user.full_name,
        reviewer_role=current_user.role,
        decision=payload.decision,
        comments=payload.comments,
    )
    db.add(rec)
    db.add(
        CaseTimeline(
            case_id=c.id,
            actor_name=current_user.full_name,
            actor_role=current_user.role,
            event_type=f"ca_{payload.decision}",
            message=f"CA decision: {payload.decision.replace('_', ' ').title()}. Comment: {payload.comments}",
        )
    )
    cust = db.query(Customer).filter(Customer.id == c.customer_id).first()
    if cust:
        db.add(
            Notification(
                user_id=cust.user_id,
                case_id=c.id,
                channel="in_app",
                title=f"CA Review Update — {c.case_number}",
                message=f"Status updated to {new_status.replace('_', ' ').title()}. {payload.comments[:140]}",
                category="approval",
                delivery_status="delivered",
            )
        )
    log_audit(
        db,
        action=f"ca_case_{payload.decision}",
        entity_type="tax_case",
        entity_id=str(c.id),
        user=current_user,
        case_id=c.id,
        details={"decision": payload.decision, "comments": payload.comments},
    )
    db.commit()
    return {"message": f"Case {c.case_number} marked as {new_status}.", "decision": payload.decision, "case_status": new_status}


@router.get("/history")
def approval_history(
    current_user: User = Depends(require_roles("ca", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(ApprovalRecord).order_by(ApprovalRecord.created_at.desc()).limit(100).all()
    out = []
    for a in rows:
        tc = db.query(TaxCase).filter(TaxCase.id == a.case_id).first()
        out.append(
            {
                "id": a.id,
                "case_id": a.case_id,
                "case_number": tc.case_number if tc else "",
                "case_title": tc.title if tc else "",
                "reviewer_name": a.reviewer_name,
                "decision": a.decision,
                "comments": a.comments,
                "created_at": a.created_at.isoformat(),
            }
        )
    return out
