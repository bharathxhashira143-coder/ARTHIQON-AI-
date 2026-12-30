from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.agents.orchestrator import execute_single_agent
from app.core.database import get_db
from app.core.security import hash_password, log_audit, mask_pan, require_roles
from app.models.entities import (
    AgentExecution,
    AIAgentConfig,
    AuditLog,
    Customer,
    Document,
    EmailMessage,
    Employee,
    Invoice,
    Notification,
    NotificationTemplate,
    Payment,
    RolePolicy,
    SystemSetting,
    TaxCase,
    User,
)
from app.schemas.common import (
    CustomerAdminUpdateRequest,
    EmailDraftRequest,
    EmailInboundRequest,
    EmployeeCreateUpdateRequest,
    InvoiceCreateRequest,
    NotificationTemplateUpdateRequest,
    PaymentRecordRequest,
    RolePolicyUpdateRequest,
    SettingUpdateRequest,
    UserAdminCreateRequest,
    UserAdminUpdateRequest,
)
from app.services.export_service import build_csv_bytes, build_excel_bytes

router = APIRouter(prefix="/api/admin", tags=["Administration"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# A. Overview & Analytics
# ---------------------------------------------------------------------------
@router.get("/dashboard")
def admin_dashboard(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).all()
    cases = db.query(TaxCase).all()
    docs = db.query(Document).count()
    payments = db.query(Payment).all()
    invoices = db.query(Invoice).all()
    execs = db.query(AgentExecution).all()
    agents = db.query(AIAgentConfig).all()
    recent_audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(10).all()

    total_rev = round(sum(p.amount for p in payments if p.status == "completed"), 2)
    pending_rev = round(sum(i.total_amount for i in invoices if i.status in ("pending", "overdue")), 2)
    overdue_cases = sum(
        1 for c in cases if c.due_date and c.due_date < utcnow() and c.status not in ("approved", "completed", "rejected")
    )

    # Status distribution for chart
    status_counts: dict[str, int] = {}
    for c in cases:
        label = c.status.replace("_", " ").title()
        status_counts[label] = status_counts.get(label, 0) + 1

    # Employee workload chart
    workload = []
    for emp in db.query(Employee).all():
        u = db.query(User).filter(User.id == emp.user_id).first()
        if u and u.role in ("accountant", "ca"):
            assigned = db.query(TaxCase).filter(
                (TaxCase.assigned_accountant_id == emp.id) | (TaxCase.assigned_ca_id == emp.id)
            ).count()
            workload.append({"name": u.full_name, "role": u.role.upper(), "assigned": assigned, "capacity": emp.max_capacity})

    # Agent performance chart
    agent_perf = [
        {
            "name": a.short_code,
            "full_name": a.name,
            "executions": a.total_executions or 0,
            "failed": a.failed_executions or 0,
            "latency_ms": a.avg_latency_ms or 0.0,
        }
        for a in agents
    ]

    return {
        "stats": {
            "total_customers": sum(1 for u in users if u.role == "customer"),
            "total_employees": db.query(Employee).count(),
            "total_accountants": sum(1 for u in users if u.role == "accountant"),
            "total_cas": sum(1 for u in users if u.role == "ca"),
            "total_users": len(users),
            "active_cases": sum(1 for c in cases if c.status not in ("approved", "completed", "rejected")),
            "pending_cases": sum(1 for c in cases if c.status in ("submitted", "doc_pending")),
            "completed_cases": sum(1 for c in cases if c.status in ("approved", "completed")),
            "overdue_cases": overdue_cases,
            "pending_approvals": sum(1 for c in cases if c.status == "pending_ca_review"),
            "documents_uploaded": docs,
            "revenue_collected": total_rev,
            "revenue_pending": pending_rev,
            "ai_executions": len(execs),
            "ai_failed": sum(1 for e in execs if e.status == "failed"),
        },
        "charts": {
            "case_status": [{"status": k, "count": v} for k, v in status_counts.items()],
            "employee_workload": workload,
            "agent_performance": agent_perf,
            "revenue_trend": [
                {"month": "Oct", "collected": round(total_rev * 0.45, 2), "pending": 4200},
                {"month": "Nov", "collected": round(total_rev * 0.68, 2), "pending": 5100},
                {"month": "Dec", "collected": total_rev, "pending": pending_rev},
            ],
        },
        "recent_activities": [
            {
                "id": a.id,
                "user_email": a.user_email,
                "user_role": a.user_role,
                "action": a.action,
                "entity_type": a.entity_type,
                "status": a.status,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_audits
        ],
    }


# ---------------------------------------------------------------------------
# B. Users Management
# ---------------------------------------------------------------------------
@router.get("/users")
def list_users(
    role: str = "",
    status: str = "",
    search: str = "",
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    if status:
        q = q.filter(User.status == status)
    rows = q.order_by(User.created_at.desc()).all()
    out = [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "phone": u.phone,
            "role": u.role,
            "status": u.status,
            "email_verified": u.email_verified,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "is_demo": u.is_demo,
            "created_at": u.created_at.isoformat(),
        }
        for u in rows
    ]
    if search:
        s = search.lower()
        out = [x for x in out if s in x["full_name"].lower() or s in x["email"].lower() or s in x["role"].lower()]
    return out


@router.post("/users", status_code=201)
def create_user(
    payload: UserAdminCreateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    if payload.role == "super_admin" and current_user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only Super Admin can create Super Admin accounts.")
    parts = [p for p in payload.full_name.strip().split() if p]
    u = User(
        org_id=current_user.org_id,
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=payload.role,
        status=payload.status,
        avatar_initials="".join(p[0].upper() for p in parts[:2]) or "AQ",
    )
    db.add(u)
    db.flush()
    if payload.role == "customer":
        db.add(Customer(user_id=u.id, org_id=u.org_id, customer_code=f"CUST-{1001 + db.query(Customer).count()}", pan_number=payload.pan_number.upper()))
    elif payload.role in ("support", "accountant", "ca"):
        db.add(Employee(user_id=u.id, org_id=u.org_id, employee_code=f"EMP-{uuid.uuid4().hex[:5].upper()}", department=payload.department, designation=payload.designation, icai_membership_no=payload.icai_membership_no))
    log_audit(db, action="user_created_by_admin", entity_type="user", entity_id=str(u.id), user=current_user, details={"email": email, "role": payload.role})
    db.commit()
    return {"id": u.id, "email": u.email, "role": u.role, "status": u.status}


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserAdminUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")
    if payload.role == "super_admin" and current_user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only Super Admin can assign Super Admin role.")
    changes = {}
    for field in ("full_name", "phone", "role", "status"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(u, field, val)
            changes[field] = val
    log_audit(db, action="user_updated_by_admin", entity_type="user", entity_id=str(u.id), user=current_user, details=changes)
    db.commit()
    return {"id": u.id, "role": u.role, "status": u.status}


# ---------------------------------------------------------------------------
# C. Employees Management
# ---------------------------------------------------------------------------
@router.get("/employees")
def list_employees(
    current_user: User = Depends(require_roles("admin", "ca", "support")),
    db: Session = Depends(get_db),
):
    emps = db.query(Employee).all()
    out = []
    for e in emps:
        u = db.query(User).filter(User.id == e.user_id).first()
        active_cnt = db.query(TaxCase).filter(
            ((TaxCase.assigned_accountant_id == e.id) | (TaxCase.assigned_ca_id == e.id)),
            TaxCase.status.notin_(["approved", "completed"]),
        ).count()
        completed_cnt = db.query(TaxCase).filter(
            ((TaxCase.assigned_accountant_id == e.id) | (TaxCase.assigned_ca_id == e.id)),
            TaxCase.status.in_(["approved", "completed"]),
        ).count()
        out.append(
            {
                "id": e.id,
                "user_id": e.user_id,
                "employee_code": e.employee_code,
                "full_name": u.full_name if u else "",
                "email": u.email if u else "",
                "phone": u.phone if u else "",
                "role": u.role if u else "",
                "department": e.department,
                "designation": e.designation,
                "icai_membership_no": e.icai_membership_no,
                "specialization": e.specialization,
                "max_capacity": e.max_capacity,
                "active_cases": active_cnt,
                "completed_cases": completed_cnt,
                "status": e.status,
            }
        )
    return out


@router.post("/employees", status_code=201)
def create_employee(
    payload: EmployeeCreateUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if not payload.email or not payload.full_name:
        raise HTTPException(status_code=400, detail="full_name and email are required.")
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    u = User(
        org_id=current_user.org_id,
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone or "",
        password_hash=hash_password(payload.password or "Arthiqon@2026"),
        role=payload.role if payload.role in ("support", "accountant", "ca", "admin") else "accountant",
        status="active",
        avatar_initials="".join(p[0].upper() for p in payload.full_name.split()[:2]) or "EM",
    )
    db.add(u)
    db.flush()
    e = Employee(
        user_id=u.id,
        org_id=u.org_id,
        employee_code=f"EMP-{uuid.uuid4().hex[:5].upper()}",
        department=payload.department or "Direct Tax",
        designation=payload.designation or "Tax Accountant",
        icai_membership_no=payload.icai_membership_no or "",
        specialization=payload.specialization or "Income Tax",
        max_capacity=payload.max_capacity or 20,
    )
    db.add(e)
    log_audit(db, action="employee_created", entity_type="employee", user=current_user, details={"email": email, "role": u.role})
    db.commit()
    return {"id": e.id, "employee_code": e.employee_code, "email": u.email}


@router.put("/employees/{emp_id}")
def update_employee(
    emp_id: int,
    payload: EmployeeCreateUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    e = db.query(Employee).filter(Employee.id == emp_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Employee not found.")
    u = db.query(User).filter(User.id == e.user_id).first()
    if u:
        if payload.full_name:
            u.full_name = payload.full_name
        if payload.phone is not None:
            u.phone = payload.phone
        if payload.role in ("support", "accountant", "ca", "admin"):
            u.role = payload.role
        if payload.status:
            u.status = payload.status
    for field in ("department", "designation", "icai_membership_no", "specialization", "max_capacity", "status"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(e, field, val)
    log_audit(db, action="employee_updated", entity_type="employee", entity_id=str(e.id), user=current_user)
    db.commit()
    return {"id": e.id, "status": e.status}


# ---------------------------------------------------------------------------
# D. Customers Management
# ---------------------------------------------------------------------------
@router.get("/customers")
def admin_list_customers(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(Customer).order_by(Customer.created_at.desc()).all()
    out = []
    for c in rows:
        u = db.query(User).filter(User.id == c.user_id).first()
        cases = db.query(TaxCase).filter(TaxCase.customer_id == c.id).count()
        docs = db.query(Document).filter(Document.customer_id == c.id).count()
        paid = sum(p.amount for p in db.query(Payment).filter(Payment.customer_id == c.id, Payment.status == "completed").all())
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
                "assigned_accountant_id": c.assigned_accountant_id,
                "cases_count": cases,
                "documents_count": docs,
                "total_paid": round(paid, 2),
                "is_demo": c.is_demo,
            }
        )
    return out


@router.put("/customers/{customer_id}")
def admin_update_customer(
    customer_id: int,
    payload: CustomerAdminUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    c = db.query(Customer).filter(Customer.id == customer_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found.")
    u = db.query(User).filter(User.id == c.user_id).first()
    if u:
        if payload.full_name:
            u.full_name = payload.full_name
        if payload.phone is not None:
            u.phone = payload.phone
    for field in ("pan_number", "taxpayer_type", "city", "state", "status", "assigned_accountant_id"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(c, field, val.upper() if field == "pan_number" else val)
    log_audit(db, action="customer_updated", entity_type="customer", entity_id=str(c.id), user=current_user)
    db.commit()
    return {"id": c.id, "status": c.status}


# ---------------------------------------------------------------------------
# E. Finance, Invoices & Payments
# ---------------------------------------------------------------------------
@router.get("/finance")
def admin_finance(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    invs = db.query(Invoice).order_by(Invoice.created_at.desc()).all()
    pays = db.query(Payment).order_by(Payment.paid_at.desc()).all()
    out_invs = []
    for i in invs:
        cust = db.query(Customer).filter(Customer.id == i.customer_id).first()
        u = db.query(User).filter(User.id == cust.user_id).first() if cust else None
        out_invs.append(
            {
                "id": i.id,
                "invoice_number": i.invoice_number,
                "customer_id": i.customer_id,
                "customer_name": u.full_name if u else "",
                "case_id": i.case_id,
                "description": i.description,
                "subtotal": i.subtotal,
                "gst_amount": i.gst_amount,
                "total_amount": i.total_amount,
                "status": i.status,
                "fee_category": i.fee_category,
                "due_date": i.due_date.isoformat() if i.due_date else None,
            }
        )
    out_pays = []
    for p in pays:
        cust = db.query(Customer).filter(Customer.id == p.customer_id).first()
        u = db.query(User).filter(User.id == cust.user_id).first() if cust else None
        out_pays.append(
            {
                "id": p.id,
                "receipt_number": p.receipt_number,
                "invoice_id": p.invoice_id,
                "customer_name": u.full_name if u else "",
                "amount": p.amount,
                "method": p.method,
                "gateway_mode": p.gateway_mode,
                "gateway_ref": p.gateway_ref,
                "payment_type": p.payment_type,
                "status": p.status,
                "paid_at": p.paid_at.isoformat(),
            }
        )
    return {
        "summary": {
            "collected_revenue": round(sum(p.amount for p in pays if p.status == "completed"), 2),
            "pending_invoices": round(sum(i.total_amount for i in invs if i.status == "pending"), 2),
            "overdue_invoices": round(sum(i.total_amount for i in invs if i.status == "overdue"), 2),
            "invoice_count": len(invs),
            "payment_count": len(pays),
        },
        "invoices": out_invs,
        "payments": out_pays,
    }


@router.post("/invoices", status_code=201)
def create_invoice(
    payload: InvoiceCreateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    gst = round(payload.subtotal * payload.gst_rate, 2)
    inv = Invoice(
        invoice_number=f"INV-AQ-2026-{db.query(Invoice).count() + 1:03d}",
        customer_id=payload.customer_id,
        case_id=payload.case_id,
        fee_category=payload.fee_category,
        description=payload.description,
        subtotal=payload.subtotal,
        gst_amount=gst,
        total_amount=round(payload.subtotal + gst, 2),
        status="pending",
        due_date=utcnow() + timedelta(days=10),
    )
    db.add(inv)
    log_audit(db, action="invoice_created", entity_type="invoice", user=current_user, details={"amount": inv.total_amount})
    db.commit()
    return {"id": inv.id, "invoice_number": inv.invoice_number, "total_amount": inv.total_amount}


@router.post("/payments", status_code=201)
def record_payment_admin(
    payload: PaymentRecordRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    inv = db.query(Invoice).filter(Invoice.id == payload.invoice_id).first() if payload.invoice_id else None
    cust_id = inv.customer_id if inv else payload.customer_id
    if not cust_id:
        raise HTTPException(status_code=400, detail="customer_id or invoice_id is required.")
    p = Payment(
        receipt_number=f"RCP-AQ-{uuid.uuid4().hex[:6].upper()}",
        invoice_id=inv.id if inv else None,
        customer_id=cust_id,
        case_id=inv.case_id if inv else payload.case_id,
        payment_type=payload.payment_type,
        amount=payload.amount,
        method=payload.method,
        gateway_mode="test",
        gateway_ref=f"admin_rec_{uuid.uuid4().hex[:6]}",
        status="completed",
    )
    db.add(p)
    if inv:
        inv.status = "paid"
    log_audit(db, action="payment_recorded", entity_type="payment", user=current_user, details={"amount": p.amount})
    db.commit()
    return {"id": p.id, "receipt_number": p.receipt_number}


# ---------------------------------------------------------------------------
# F. Notifications & Emails
# ---------------------------------------------------------------------------
@router.get("/notifications")
def admin_notifications(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    templates = db.query(NotificationTemplate).all()
    history = db.query(Notification).order_by(Notification.created_at.desc()).limit(50).all()
    return {
        "templates": [
            {
                "id": t.id,
                "code": t.code,
                "name": t.name,
                "channel": t.channel,
                "subject": t.subject,
                "body": t.body,
                "is_active": t.is_active,
            }
            for t in templates
        ],
        "history": [
            {
                "id": n.id,
                "user_id": n.user_id,
                "channel": n.channel,
                "title": n.title,
                "category": n.category,
                "delivery_status": n.delivery_status,
                "created_at": n.created_at.isoformat(),
            }
            for n in history
        ],
    }


@router.put("/notifications/templates/{template_id}")
def update_notification_template(
    template_id: int,
    payload: NotificationTemplateUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    t = db.query(NotificationTemplate).filter(NotificationTemplate.id == template_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Template not found.")
    for field in ("name", "subject", "body", "is_active"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(t, field, val)
    db.commit()
    return {"id": t.id, "name": t.name, "is_active": t.is_active}


@router.get("/emails")
def list_emails(
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(EmailMessage).order_by(EmailMessage.created_at.desc()).limit(100).all()
    return [
        {
            "id": m.id,
            "direction": m.direction,
            "provider": m.provider,
            "sender": m.sender,
            "recipient": m.recipient,
            "subject": m.subject,
            "body": m.body,
            "classification": m.classification,
            "matched_customer_id": m.matched_customer_id,
            "matched_case_id": m.matched_case_id,
            "suggested_draft": m.suggested_draft,
            "suggested_create_case": m.suggested_create_case,
            "status": m.status,
            "created_at": m.created_at.isoformat(),
        }
        for m in rows
    ]


@router.post("/emails/inbound-demo", status_code=201)
def simulate_inbound_email(
    payload: EmailInboundRequest,
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db),
):
    m = EmailMessage(
        direction="inbound",
        provider="demo",
        sender=payload.sender,
        recipient="ops@arthiqon.ai",
        subject=payload.subject,
        body=payload.body,
        status="received",
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    execute_single_agent(
        db,
        "email_intelligence",
        email_id=m.id,
        triggered_by_name=current_user.full_name,
        triggered_by_role=current_user.role,
    )
    db.refresh(m)
    return {
        "id": m.id,
        "classification": m.classification,
        "suggested_draft": m.suggested_draft,
        "suggested_create_case": m.suggested_create_case,
    }


@router.post("/emails/draft", status_code=201)
def draft_or_simulate_email(
    payload: EmailDraftRequest,
    current_user: User = Depends(require_roles("support", "admin")),
    db: Session = Depends(get_db),
):
    status_val = "simulated_sent" if payload.simulate_send else "drafted"
    m = EmailMessage(
        direction="outbound",
        provider="demo",
        sender="ops@arthiqon.ai",
        recipient=payload.recipient,
        subject=payload.subject,
        body=payload.body,
        classification="Outbound Reply",
        matched_customer_id=payload.matched_customer_id,
        matched_case_id=payload.matched_case_id,
        status=status_val,
    )
    db.add(m)
    db.commit()
    return {
        "id": m.id,
        "status": status_val,
        "note": "Demo mode: no real email was transmitted because Gmail/MS Graph/SMTP credentials are not configured.",
    }


# ---------------------------------------------------------------------------
# G. Reports & Exports (CSV / Excel)
# ---------------------------------------------------------------------------
@router.get("/reports/export/{report_type}")
def export_report(
    report_type: str,
    fmt: str = "csv",
    current_user: User = Depends(require_roles("admin", "ca")),
    db: Session = Depends(get_db),
):
    if report_type == "cases":
        headers = ["case_number", "title", "service_type", "assessment_year", "status", "priority", "progress_percent", "service_fee"]
        rows = [{h: getattr(c, h) for h in headers} for c in db.query(TaxCase).all()]
    elif report_type == "customers":
        headers = ["customer_code", "full_name", "email", "pan_masked", "taxpayer_type", "city", "status"]
        rows = []
        for c in db.query(Customer).all():
            u = db.query(User).filter(User.id == c.user_id).first()
            rows.append({"customer_code": c.customer_code, "full_name": u.full_name if u else "", "email": u.email if u else "", "pan_masked": mask_pan(c.pan_number), "taxpayer_type": c.taxpayer_type, "city": c.city, "status": c.status})
    elif report_type == "revenue":
        headers = ["invoice_number", "description", "subtotal", "gst_amount", "total_amount", "status", "fee_category"]
        rows = [{h: getattr(i, h) for h in headers} for i in db.query(Invoice).all()]
    elif report_type == "ai":
        headers = ["run_id", "agent_slug", "pipeline_name", "status", "engine_mode", "latency_ms", "requires_human_review", "created_at"]
        rows = [{h: (getattr(e, h).isoformat() if h == "created_at" else getattr(e, h)) for h in headers} for e in db.query(AgentExecution).all()]
    elif report_type == "employees":
        headers = ["employee_code", "full_name", "email", "department", "designation", "status"]
        rows = []
        for e in db.query(Employee).all():
            u = db.query(User).filter(User.id == e.user_id).first()
            rows.append({"employee_code": e.employee_code, "full_name": u.full_name if u else "", "email": u.email if u else "", "department": e.department, "designation": e.designation, "status": e.status})
    else:
        raise HTTPException(status_code=400, detail="Unknown report type.")

    if fmt.lower() == "xlsx":
        content = build_excel_bytes(f"ARTHIQON_{report_type}", headers, rows)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="arthiqon_{report_type}_report.xlsx"'},
        )
    content = build_csv_bytes(headers, rows)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="arthiqon_{report_type}_report.csv"'},
    )


# ---------------------------------------------------------------------------
# H. Immutable Audit Logs (Read/Filter Only — No Edit/Delete Endpoints!)
# ---------------------------------------------------------------------------
@router.get("/audit-logs")
def list_audit_logs(
    action: str = "",
    user_email: str = "",
    case_id: Optional[int] = None,
    limit: int = 120,
    current_user: User = Depends(require_roles("admin", "ca", "operations_manager", "auditor")),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    if user_email:
        q = q.filter(AuditLog.user_email.ilike(f"%{user_email}%"))
    if case_id:
        q = q.filter(AuditLog.case_id == case_id)
    rows = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "user_email": r.user_email,
            "user_role": r.user_role,
            "action": r.action,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "case_id": r.case_id,
            "details": r.details,
            "ip_address": r.ip_address,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# I. Role Policies & System Settings
# ---------------------------------------------------------------------------
@router.get("/roles")
def list_role_policies(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(RolePolicy).all()
    return [
        {
            "id": r.id,
            "role": r.role,
            "label": r.label,
            "description": r.description,
            "permissions": r.permissions or [],
        }
        for r in rows
    ]


@router.put("/roles/{role_name}")
def update_role_policy(
    role_name: str,
    payload: RolePolicyUpdateRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    r = db.query(RolePolicy).filter(RolePolicy.role == role_name).first()
    if not r:
        raise HTTPException(status_code=404, detail="Role policy not found.")
    if payload.label is not None:
        r.label = payload.label
    if payload.description is not None:
        r.description = payload.description
    if payload.permissions is not None:
        r.permissions = payload.permissions
    log_audit(db, action="role_policy_updated", entity_type="role_policy", entity_id=role_name, user=current_user)
    db.commit()
    return {"role": r.role, "permissions": r.permissions}


@router.get("/settings")
def get_system_settings(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.category.asc()).all()
    return [
        {
            "id": s.id,
            "category": s.category,
            "key": s.key,
            "value": "••••••" if s.is_secret else s.value,
            "description": s.description,
            "is_secret": s.is_secret,
        }
        for s in rows
    ]


@router.put("/settings")
def update_system_settings(
    payload: SettingUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    updated = []
    for k, v in payload.settings.items():
        s = db.query(SystemSetting).filter(SystemSetting.key == k).first()
        if s:
            s.value = v
            updated.append(k)
    log_audit(db, action="system_settings_updated", entity_type="system_setting", user=current_user, details={"keys": updated})
    db.commit()
    return {"updated": updated}
