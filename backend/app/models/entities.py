from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# 1. Organisation & Identity
# ---------------------------------------------------------------------------
class Organisation(Base):
    __tablename__ = "organisations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(180), nullable=False)
    code = Column(String(40), unique=True, nullable=False, index=True)
    firm_registration_no = Column(String(80), default="")
    gstin = Column(String(20), default="")
    email = Column(String(180), default="")
    phone = Column(String(30), default="")
    city = Column(String(80), default="Bengaluru")
    state = Column(String(80), default="Karnataka")
    plan = Column(String(40), default="enterprise")
    status = Column(String(20), default="active")
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, ForeignKey("organisations.id"), nullable=True, index=True)
    full_name = Column(String(140), nullable=False)
    email = Column(String(180), unique=True, nullable=False, index=True)
    phone = Column(String(30), default="")
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="customer", index=True)
    status = Column(String(20), nullable=False, default="active", index=True)
    email_verified = Column(Boolean, default=False)
    avatar_initials = Column(String(4), default="AQ")
    theme_preference = Column(String(20), default="light")
    accent_color = Column(String(20), default="blue")
    last_login_at = Column(DateTime, nullable=True)
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    customer_profile = relationship("Customer", back_populates="user", uselist=False)
    employee_profile = relationship("Employee", back_populates="user", uselist=False)


class RolePolicy(Base):
    __tablename__ = "role_policies"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String(30), unique=True, nullable=False, index=True)
    label = Column(String(80), nullable=False)
    description = Column(Text, default="")
    permissions = Column(JSON, default=list)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class LoginHistory(Base):
    __tablename__ = "login_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    email = Column(String(180), nullable=False, index=True)
    status = Column(String(20), nullable=False)  # success, failed, locked
    ip_address = Column(String(60), default="local")
    user_agent = Column(String(255), default="")
    reason = Column(String(180), default="")
    created_at = Column(DateTime, default=utcnow, nullable=False)


class OtpToken(Base):
    __tablename__ = "otp_tokens"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(180), nullable=False, index=True)
    purpose = Column(String(30), nullable=False)  # verify_email, reset_password, mfa
    code_hash = Column(String(255), nullable=False)
    is_used = Column(Boolean, default=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


# ---------------------------------------------------------------------------
# 2. Customers & Employees
# ---------------------------------------------------------------------------
class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    org_id = Column(Integer, ForeignKey("organisations.id"), nullable=True, index=True)
    customer_code = Column(String(30), unique=True, nullable=False, index=True)
    pan_number = Column(String(20), default="")
    aadhaar_last4 = Column(String(4), default="")
    date_of_birth = Column(String(20), default="")
    taxpayer_type = Column(String(40), default="Individual - Salaried")
    address = Column(Text, default="")
    city = Column(String(80), default="")
    state = Column(String(80), default="")
    pincode = Column(String(12), default="")
    employer_name = Column(String(160), default="")
    preferred_regime = Column(String(20), default="new")
    consent_accepted = Column(Boolean, default=True)
    consent_timestamp = Column(DateTime, nullable=True)
    assigned_accountant_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    status = Column(String(20), default="active")
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="customer_profile")
    cases = relationship("TaxCase", back_populates="customer")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    org_id = Column(Integer, ForeignKey("organisations.id"), nullable=True, index=True)
    employee_code = Column(String(30), unique=True, nullable=False, index=True)
    department = Column(String(80), default="Direct Tax")
    designation = Column(String(100), default="Tax Accountant")
    icai_membership_no = Column(String(40), default="")
    specialization = Column(String(120), default="Income Tax & TDS")
    max_capacity = Column(Integer, default=20)
    status = Column(String(20), default="active")
    joined_at = Column(DateTime, default=utcnow, nullable=False)
    is_demo = Column(Boolean, default=False)

    user = relationship("User", back_populates="employee_profile")


# ---------------------------------------------------------------------------
# 3. Cases, Notes, Clarifications, Support Queries
# ---------------------------------------------------------------------------
class TaxCase(Base):
    __tablename__ = "tax_cases"

    id = Column(Integer, primary_key=True, index=True)
    case_number = Column(String(40), unique=True, nullable=False, index=True)
    org_id = Column(Integer, ForeignKey("organisations.id"), nullable=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    assigned_accountant_id = Column(Integer, ForeignKey("employees.id"), nullable=True, index=True)
    assigned_ca_id = Column(Integer, ForeignKey("employees.id"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    service_type = Column(String(100), nullable=False)  # ITR-1 Filing, ITR-2 Capital Gains, ITR-3 Business, Notice Response
    assessment_year = Column(String(20), nullable=False, index=True)
    status = Column(String(40), nullable=False, default="submitted", index=True)
    # submitted, doc_pending, under_ai_processing, in_progress, clarification_needed, pending_ca_review, changes_requested, approved, rejected, completed, escalated
    priority = Column(String(20), default="medium", index=True)  # low, medium, high, urgent
    progress_percent = Column(Integer, default=10)
    service_fee = Column(Float, default=2499.0)
    due_date = Column(DateTime, nullable=True)
    description = Column(Text, default="")
    ai_summary = Column(Text, default="")
    checklist = Column(JSON, default=list)
    # Filing milestone, acknowledgement & refund tracking (separate from professional fees)
    filing_status = Column(String(30), default="not_filed")  # not_filed, ready_to_file, filed_assisted, e_verified, processed
    acknowledgement_no = Column(String(60), default="")
    filed_at = Column(DateTime, nullable=True)
    refund_status = Column(String(30), default="not_applicable")  # not_applicable, pending, issued, adjusted
    refund_amount = Column(Float, default=0.0)
    sla_hours = Column(Integer, default=72)
    sla_breached = Column(Boolean, default=False)
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    customer = relationship("Customer", back_populates="cases")
    documents = relationship("Document", back_populates="tax_case")
    timeline = relationship("CaseTimeline", back_populates="tax_case", order_by="CaseTimeline.created_at.desc()")


class CaseTimeline(Base):
    __tablename__ = "case_timeline"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=False, index=True)
    actor_name = Column(String(120), nullable=False)
    actor_role = Column(String(40), nullable=False)
    event_type = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    meta = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    tax_case = relationship("TaxCase", back_populates="timeline")


class CaseNote(Base):
    __tablename__ = "case_notes"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    author_name = Column(String(120), nullable=False)
    author_role = Column(String(40), nullable=False)
    content = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class ClarificationRequest(Base):
    __tablename__ = "clarification_requests"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=False, index=True)
    requested_by_name = Column(String(120), nullable=False)
    requested_by_role = Column(String(40), nullable=False)
    question = Column(Text, nullable=False)
    response = Column(Text, default="")
    status = Column(String(20), default="open")  # open, answered, resolved
    created_at = Column(DateTime, default=utcnow, nullable=False)
    answered_at = Column(DateTime, nullable=True)


class SupportQuery(Base):
    __tablename__ = "support_queries"

    id = Column(Integer, primary_key=True, index=True)
    ticket_number = Column(String(30), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True)
    subject = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(60), default="general")
    detected_intent = Column(String(60), default="")
    priority = Column(String(20), default="medium")
    status = Column(String(30), default="open")  # open, in_progress, escalated, resolved
    ai_response = Column(Text, default="")
    human_response = Column(Text, default="")
    assigned_to_name = Column(String(120), default="")
    needs_human = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


# ---------------------------------------------------------------------------
# 4. Documents & Extraction Intelligence
# ---------------------------------------------------------------------------
class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    content_type = Column(String(120), default="application/octet-stream")
    file_size_bytes = Column(Integer, default=0)
    sha256_hash = Column(String(64), default="", index=True)
    category = Column(String(80), default="Other")  # Form 16, AIS, Form 26AS, Bank Statement, Rent Receipt, Investment Proof, Donation Receipt, Capital Gains, Tax Challan, Other
    assessment_year = Column(String(20), default="AY 2026-27")
    status = Column(String(30), default="uploaded")  # uploaded, processing, processed, verified, rejected, error
    processing_status = Column(String(30), default="pending")  # pending, running, completed, failed
    is_duplicate = Column(Boolean, default=False)
    duplicate_of_id = Column(Integer, nullable=True)
    malware_scan_status = Column(String(40), default="hook_not_configured")
    version = Column(Integer, default=1)
    page_count = Column(Integer, default=1)
    error_message = Column(Text, default="")
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    tax_case = relationship("TaxCase", back_populates="documents")
    extractions = relationship("ExtractedData", back_populates="document")


class ExtractedData(Base):
    __tablename__ = "extracted_data"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    detected_doc_type = Column(String(80), default="Unknown")
    summary = Column(Text, default="")
    fields = Column(JSON, default=dict)
    missing_fields = Column(JSON, default=list)
    source_references = Column(JSON, default=list)  # [{field, page, snippet}]
    confidence = Column(Float, default=0.0)
    engine_mode = Column(String(40), default="deterministic")  # ollama, openai, deterministic
    reviewed_by_name = Column(String(120), default="")
    is_verified = Column(Boolean, default=False)
    corrections = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    document = relationship("Document", back_populates="extractions")


# ---------------------------------------------------------------------------
# 5. Financial Transactions & Workpapers
# ---------------------------------------------------------------------------
class FinancialTransaction(Base):
    __tablename__ = "financial_transactions"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True, index=True)
    assessment_year = Column(String(20), default="AY 2026-27", index=True)
    txn_date = Column(String(20), nullable=False)
    description = Column(String(300), nullable=False)
    reference_no = Column(String(80), default="")
    amount = Column(Float, nullable=False)
    txn_type = Column(String(10), nullable=False)  # credit, debit
    category = Column(String(60), default="Unclassified")  # Salary, Interest, Rent, Dividend, Refund, Transfer, Investment, Expense, Tax Payment, Unclassified
    ai_suggested_category = Column(String(60), default="")
    confidence = Column(Float, default=0.75)
    source_page = Column(Integer, default=1)
    is_unusual = Column(Boolean, default=False)
    is_duplicate = Column(Boolean, default=False)
    is_unmatched = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    notes = Column(String(255), default="")
    # Customer clarification tied to specific transaction
    clarification_status = Column(String(20), default="none")  # none, requested, answered, resolved
    clarification_question = Column(Text, default="")
    customer_explanation = Column(Text, default="")
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Workpaper(Base):
    __tablename__ = "workpapers"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    assessment_year = Column(String(20), nullable=False)
    title = Column(String(200), nullable=False)
    version = Column(Integer, default=1)
    status = Column(String(30), default="draft")  # draft, ready_for_review, approved, revision_requested
    gross_salary = Column(Float, default=0.0)
    interest_income = Column(Float, default=0.0)
    rental_income = Column(Float, default=0.0)
    capital_gains = Column(Float, default=0.0)
    other_income = Column(Float, default=0.0)
    total_income = Column(Float, default=0.0)
    deductions_80c_80d = Column(Float, default=0.0)
    tds_claimed = Column(Float, default=0.0)
    estimated_tax_old = Column(Float, default=0.0)
    estimated_tax_new = Column(Float, default=0.0)
    recommended_regime = Column(String(20), default="new")
    missing_items = Column(JSON, default=list)
    summary = Column(Text, default="")
    data_snapshot = Column(JSON, default=dict)
    prepared_by_name = Column(String(120), default="Tax Workpaper Assistant")
    ai_generated = Column(Boolean, default=True)
    disclaimer = Column(
        String(300),
        default="AI-prepared draft workpaper. Requires independent verification and approval by a qualified Chartered Accountant before filing.",
    )
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


# ---------------------------------------------------------------------------
# 6. Multi-Agent AI Ecosystem
# ---------------------------------------------------------------------------
class AIAgentConfig(Base):
    __tablename__ = "ai_agents"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(60), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    short_code = Column(String(20), default="AGT")
    description = Column(Text, default="")
    instructions = Column(Text, default="")
    prompt_version = Column(String(20), default="v1.0.0")
    tools = Column(JSON, default=list)
    permissions = Column(JSON, default=list)
    is_enabled = Column(Boolean, default=True)
    status = Column(String(20), default="idle")  # idle, active, error, disabled
    max_retries = Column(Integer, default=2)
    timeout_seconds = Column(Integer, default=30)
    provider = Column(String(30), default="ollama")
    model_name = Column(String(80), default="llama3.2")
    total_executions = Column(Integer, default=0)
    failed_executions = Column(Integer, default=0)
    avg_latency_ms = Column(Float, default=0.0)
    last_run_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), index=True, nullable=False)
    agent_slug = Column(String(60), ForeignKey("ai_agents.slug"), nullable=False, index=True)
    pipeline_name = Column(String(80), default="single_agent")
    step_order = Column(Integer, default=1)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    triggered_by_name = Column(String(120), default="System")
    triggered_by_role = Column(String(40), default="system")
    status = Column(String(30), default="queued", index=True)  # queued, running, completed, failed, awaiting_approval
    engine_mode = Column(String(40), default="deterministic")  # ollama, openai, deterministic
    input_summary = Column(JSON, default=dict)
    output_summary = Column(JSON, default=dict)
    error_message = Column(Text, default="")
    latency_ms = Column(Float, default=0.0)
    retry_count = Column(Integer, default=0)
    requires_human_review = Column(Boolean, default=False)
    reviewed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)


class AgentTask(Base):
    __tablename__ = "agent_tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    task_type = Column(String(60), nullable=False)
    agent_slug = Column(String(60), ForeignKey("ai_agents.slug"), nullable=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    priority = Column(String(20), default="medium")
    status = Column(String(30), default="pending")  # pending, in_progress, completed, blocked
    due_date = Column(DateTime, nullable=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow, nullable=False)


# ---------------------------------------------------------------------------
# 7. Emails, Notifications, Payments, Approvals, Audit
# ---------------------------------------------------------------------------
class EmailMessage(Base):
    __tablename__ = "email_messages"

    id = Column(Integer, primary_key=True, index=True)
    direction = Column(String(15), default="inbound")  # inbound, outbound
    provider = Column(String(30), default="demo")  # demo, gmail, ms_graph, smtp
    sender = Column(String(180), nullable=False)
    recipient = Column(String(180), nullable=False)
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    classification = Column(String(60), default="Unclassified")  # Enquiry, Document Submission, Complaint, Follow-up, Billing
    matched_customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    matched_case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True)
    suggested_draft = Column(Text, default="")
    suggested_create_case = Column(Boolean, default=False)
    status = Column(String(30), default="received")  # received, drafted, queued, sent, delivered, failed, simulated_sent
    created_at = Column(DateTime, default=utcnow, nullable=False)


class NotificationTemplate(Base):
    __tablename__ = "notification_templates"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(60), unique=True, nullable=False)
    name = Column(String(140), nullable=False)
    channel = Column(String(20), default="in_app")  # in_app, email, sms
    subject = Column(String(200), default="")
    body = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True)
    channel = Column(String(20), default="in_app")
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(40), default="info")  # info, reminder, approval, assignment, alert
    delivery_status = Column(String(30), default="delivered")  # drafted, queued, simulated, delivered, failed
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(40), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True)
    fee_category = Column(String(40), default="professional_service_fee")  # Strictly separated from government tax
    description = Column(String(255), nullable=False)
    subtotal = Column(Float, nullable=False)
    gst_amount = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    status = Column(String(20), default="pending")  # pending, paid, overdue, cancelled
    due_date = Column(DateTime, nullable=True)
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    receipt_number = Column(String(40), unique=True, nullable=False, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True)
    payment_type = Column(String(40), default="professional_service_fee")  # professional_service_fee vs govt_tax_challan_info
    amount = Column(Float, nullable=False)
    method = Column(String(40), default="UPI (Test Mode)")
    gateway_mode = Column(String(20), default="test")
    gateway_ref = Column(String(80), default="")
    status = Column(String(20), default="completed")  # pending, completed, failed, refunded
    paid_at = Column(DateTime, default=utcnow, nullable=False)
    is_demo = Column(Boolean, default=False)


class ApprovalRecord(Base):
    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=False, index=True)
    workpaper_id = Column(Integer, ForeignKey("workpapers.id"), nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reviewer_name = Column(String(120), nullable=False)
    reviewer_role = Column(String(40), default="ca")
    decision = Column(String(30), nullable=False)  # approved, rejected, returned_for_correction
    comments = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow, nullable=False)


class AuditLog(Base):
    """Immutable audit log — application provides read/filter APIs only."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    user_email = Column(String(180), default="system", index=True)
    user_role = Column(String(40), default="system")
    action = Column(String(80), nullable=False, index=True)
    entity_type = Column(String(60), nullable=False, index=True)
    entity_id = Column(String(60), nullable=True)
    case_id = Column(Integer, nullable=True, index=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(60), default="local")
    status = Column(String(20), default="success")
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(40), nullable=False, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(JSON, default=None)
    description = Column(String(255), default="")
    is_secret = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


# ---------------------------------------------------------------------------
# 8. Client Operations Modules (Checklists, Tax Challans, KB, Exception Queue)
# ---------------------------------------------------------------------------
class ChecklistTemplate(Base):
    """Dynamic document checklists configured per service type & assessment year."""

    __tablename__ = "checklist_templates"

    id = Column(Integer, primary_key=True, index=True)
    service_type = Column(String(100), nullable=False, index=True)
    assessment_year = Column(String(20), default="AY 2026-27", index=True)
    version = Column(Integer, default=1)
    items = Column(JSON, default=list)  # [{code, label, category, required}]
    is_active = Column(Boolean, default=True)
    updated_by_name = Column(String(120), default="System")
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class TaxChallan(Base):
    """Government tax payments (Challan 280 / Advance Tax / Self-Assessment Tax).
    Strictly separated from professional firm service fee Invoices/Payments.
    """

    __tablename__ = "tax_challans"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    challan_type = Column(String(60), default="Self-Assessment Tax")  # Advance Tax, Self-Assessment Tax, Regular Assessment
    assessment_year = Column(String(20), default="AY 2026-27", index=True)
    bsr_code = Column(String(20), default="")
    cin_number = Column(String(40), default="")
    amount = Column(Float, nullable=False)
    status = Column(String(20), default="pending")  # pending, paid, verified
    paid_date = Column(String(20), default="")
    notes = Column(Text, default="")
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class KnowledgeBaseArticle(Base):
    """Firm-approved FAQ & policy articles used for grounded AI support replies."""

    __tablename__ = "knowledge_base_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(60), default="general", index=True)
    content = Column(Text, nullable=False)
    tags = Column(JSON, default=list)
    version = Column(Integer, default=1)
    is_approved = Column(Boolean, default=True)
    updated_by_name = Column(String(120), default="ARTHIQON Admin")
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class ExceptionTask(Base):
    """Human exception & escalation queue for unmatched customers, unreadable docs,
    low AI confidence, data conflicts, complaints, payment failures, or tax judgments.
    """

    __tablename__ = "exception_tasks"

    id = Column(Integer, primary_key=True, index=True)
    exception_type = Column(String(50), nullable=False, index=True)
    severity = Column(String(20), default="medium", index=True)  # low, medium, high, urgent
    status = Column(String(20), default="open", index=True)  # open, assigned, resolved
    title = Column(String(200), nullable=False)
    reason = Column(Text, default="")
    source_entity = Column(String(50), default="")
    source_id = Column(String(50), default="")
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True, index=True)
    assigned_to_name = Column(String(120), default="")
    resolution_notes = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)


class ChatConversation(Base):
    """Persistent multi-turn ChatGPT-style conversation thread isolated per user."""

    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("tax_cases.id"), nullable=True, index=True)
    title = Column(String(200), default="New Conversation")
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    messages = relationship(
        "ChatMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at.asc()",
    )


class ChatMessage(Base):
    """Individual turn inside a ChatConversation with grounded source citations."""

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    engine_mode = Column(String(30), default="grounded_fallback")  # ollama, openai, grounded_fallback
    model_name = Column(String(80), default="")
    citations = Column(JSON, default=list)
    needs_human = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    conversation = relationship("ChatConversation", back_populates="messages")


Index("ix_cases_status_ay", TaxCase.status, TaxCase.assessment_year)
Index("ix_txns_customer_ay", FinancialTransaction.customer_id, FinancialTransaction.assessment_year)
