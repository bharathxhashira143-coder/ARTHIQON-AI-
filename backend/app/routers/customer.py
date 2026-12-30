from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.orchestrator import execute_single_agent
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, log_audit, mask_pan, require_roles
from app.models.entities import (
    ClarificationRequest,
    Customer,
    Document,
    Invoice,
    Notification,
    Payment,
    SupportQuery,
    TaxCase,
    User,
)
from app.schemas.common import PaymentRecordRequest, SupportQueryCreateRequest

router = APIRouter(prefix="/api/customer", tags=["Customer Portal"])
settings = get_settings()


def _get_customer(db: Session, user: User) -> Customer:
    cust = db.query(Customer).filter(Customer.user_id == user.id).first()
    if not cust:
        cust = Customer(
            user_id=user.id,
            org_id=user.org_id,
            customer_code=f"CUST-{1001 + db.query(Customer).count()}",
        )
        db.add(cust)
        db.commit()
        db.refresh(cust)
    return cust


@router.get("/overview")
def customer_overview(
    current_user: User = Depends(require_roles("customer", "admin")),
    db: Session = Depends(get_db),
):
    cust = _get_customer(db, current_user)
    cases = db.query(TaxCase).filter(TaxCase.customer_id == cust.id).order_by(TaxCase.updated_at.desc()).all()
    docs = db.query(Document).filter(Document.customer_id == cust.id).all()
    notifs = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(8)
        .all()
    )
    invoices = db.query(Invoice).filter(Invoice.customer_id == cust.id).all()
    pending_clars = (
        db.query(ClarificationRequest)
        .join(TaxCase, ClarificationRequest.case_id == TaxCase.id)
        .filter(TaxCase.customer_id == cust.id, ClarificationRequest.status == "open")
        .count()
    )

    active_cases = [c for c in cases if c.status not in ("approved", "completed", "rejected")]
    completed_cases = [c for c in cases if c.status in ("approved", "completed")]
    pending_inv_amt = round(sum(i.total_amount for i in invoices if i.status in ("pending", "overdue")), 2)

    return {
        "welcome_name": current_user.full_name,
        "customer_code": cust.customer_code,
        "pan_masked": mask_pan(cust.pan_number),
        "taxpayer_type": cust.taxpayer_type,
        "current_assessment_year": settings.CURRENT_ASSESSMENT_YEAR,
        "stats": {
            "active_cases": len(active_cases),
            "completed_cases": len(completed_cases),
            "documents_uploaded": len(docs),
            "pending_clarifications": pending_clars,
            "pending_payment_amount": pending_inv_amt,
            "unread_notifications": sum(1 for n in notifs if not n.is_read),
        },
        "recent_cases": [
            {
                "id": c.id,
                "case_number": c.case_number,
                "title": c.title,
                "service_type": c.service_type,
                "assessment_year": c.assessment_year,
                "status": c.status,
                "progress_percent": c.progress_percent,
                "priority": c.priority,
                "due_date": c.due_date.isoformat() if c.due_date else None,
            }
            for c in cases[:5]
        ],
        "recent_notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in notifs
        ],
    }


@router.get("/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": n.id,
            "case_id": n.case_id,
            "channel": n.channel,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "delivery_status": n.delivery_status,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.get("/notifications/unread-count")
def unread_notifications_count(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)  # noqa: E712
        .count()
    )
    return {"unread": count}


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/notifications/read-all")
def mark_all_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).update({"is_read": True})  # noqa: E712
    db.commit()
    return {"message": "All notifications marked as read."}


@router.get("/support")
def list_customer_queries(
    current_user: User = Depends(require_roles("customer", "admin")),
    db: Session = Depends(get_db),
):
    cust = _get_customer(db, current_user)
    rows = (
        db.query(SupportQuery)
        .filter(SupportQuery.customer_id == cust.id)
        .order_by(SupportQuery.created_at.desc())
        .all()
    )
    return [
        {
            "id": q.id,
            "ticket_number": q.ticket_number,
            "case_id": q.case_id,
            "subject": q.subject,
            "message": q.message,
            "category": q.category,
            "detected_intent": q.detected_intent,
            "status": q.status,
            "priority": q.priority,
            "ai_response": q.ai_response,
            "human_response": q.human_response,
            "needs_human": q.needs_human,
            "created_at": q.created_at.isoformat(),
        }
        for q in rows
    ]


@router.post("/support", status_code=201)
def create_support_query(
    payload: SupportQueryCreateRequest,
    current_user: User = Depends(require_roles("customer", "admin")),
    db: Session = Depends(get_db),
):
    cust = _get_customer(db, current_user)
    ticket_no = f"TKT-{3000 + db.query(SupportQuery).count() + 1}"

    # Run Customer Intelligence Agent automatically
    ai_intent = "general_enquiry"
    ai_reply = ""
    needs_human = False
    try:
        exec_rec = execute_single_agent(
            db,
            "customer_intelligence",
            case_id=payload.case_id,
            query=f"{payload.subject}. {payload.message}",
            triggered_by_name=current_user.full_name,
            triggered_by_role=current_user.role,
        )
        out = exec_rec.output_summary or {}
        ai_intent = out.get("detected_intent", "general_enquiry")
        ai_reply = out.get("response", "")
        needs_human = bool(out.get("needs_human", False))
    except Exception:
        ai_reply = "Your query has been received. A support executive will respond shortly."

    q = SupportQuery(
        ticket_number=ticket_no,
        customer_id=cust.id,
        case_id=payload.case_id,
        subject=payload.subject,
        message=payload.message,
        category=payload.category,
        detected_intent=ai_intent,
        priority="high" if needs_human else "medium",
        status="escalated" if needs_human else "open",
        ai_response=ai_reply,
        needs_human=needs_human,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return {
        "id": q.id,
        "ticket_number": q.ticket_number,
        "detected_intent": q.detected_intent,
        "ai_response": q.ai_response,
        "needs_human": q.needs_human,
        "status": q.status,
        "created_at": q.created_at.isoformat(),
    }


@router.get("/payments")
def customer_payments(
    current_user: User = Depends(require_roles("customer", "admin")),
    db: Session = Depends(get_db),
):
    cust = _get_customer(db, current_user)
    invoices = db.query(Invoice).filter(Invoice.customer_id == cust.id).order_by(Invoice.created_at.desc()).all()
    payments = db.query(Payment).filter(Payment.customer_id == cust.id).order_by(Payment.paid_at.desc()).all()
    return {
        "payment_mode": settings.PAYMENT_MODE,
        "separation_note": "Professional service fees billed by the firm are strictly separated from government income-tax challan payments.",
        "invoices": [
            {
                "id": i.id,
                "invoice_number": i.invoice_number,
                "case_id": i.case_id,
                "fee_category": i.fee_category,
                "description": i.description,
                "subtotal": i.subtotal,
                "gst_amount": i.gst_amount,
                "total_amount": i.total_amount,
                "status": i.status,
                "due_date": i.due_date.isoformat() if i.due_date else None,
            }
            for i in invoices
        ],
        "payments": [
            {
                "id": p.id,
                "receipt_number": p.receipt_number,
                "invoice_id": p.invoice_id,
                "payment_type": p.payment_type,
                "amount": p.amount,
                "method": p.method,
                "gateway_mode": p.gateway_mode,
                "gateway_ref": p.gateway_ref,
                "status": p.status,
                "paid_at": p.paid_at.isoformat(),
            }
            for p in payments
        ],
    }


@router.post("/payments/pay")
def pay_invoice_test_mode(
    payload: PaymentRecordRequest,
    current_user: User = Depends(require_roles("customer", "admin")),
    db: Session = Depends(get_db),
):
    cust = _get_customer(db, current_user)
    inv = None
    if payload.invoice_id:
        inv = db.query(Invoice).filter(Invoice.id == payload.invoice_id, Invoice.customer_id == cust.id).first()
        if not inv:
            raise HTTPException(status_code=404, detail="Invoice not found.")
        if inv.status == "paid":
            raise HTTPException(status_code=400, detail="Invoice is already paid.")

    pay = Payment(
        receipt_number=f"RCP-AQ-{uuid.uuid4().hex[:6].upper()}",
        invoice_id=inv.id if inv else None,
        customer_id=cust.id,
        case_id=inv.case_id if inv else payload.case_id,
        payment_type="professional_service_fee",
        amount=inv.total_amount if inv else payload.amount,
        method=payload.method,
        gateway_mode=settings.PAYMENT_MODE,
        gateway_ref=f"test_txn_{uuid.uuid4().hex[:8]}",
        status="completed",
        paid_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(pay)
    if inv:
        inv.status = "paid"
    log_audit(
        db,
        action="payment_completed_test_mode",
        entity_type="payment",
        user=current_user,
        details={"amount": pay.amount, "mode": settings.PAYMENT_MODE, "receipt": pay.receipt_number},
    )
    db.commit()
    db.refresh(pay)
    return {
        "message": "Payment recorded in TEST MODE (no real card/UPI charge performed).",
        "receipt_number": pay.receipt_number,
        "amount": pay.amount,
        "status": pay.status,
        "gateway_mode": pay.gateway_mode,
    }
