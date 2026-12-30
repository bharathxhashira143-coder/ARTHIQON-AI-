from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.agents.orchestrator import ensure_default_agents
from app.core.permissions import ROLE_LABELS, ROLE_PERMISSIONS, ROLES
from app.core.security import hash_password
from app.models.entities import (
    AgentExecution,
    AgentTask,
    AIAgentConfig,
    ApprovalRecord,
    AuditLog,
    CaseNote,
    CaseTimeline,
    ChecklistTemplate,
    ClarificationRequest,
    Customer,
    Document,
    EmailMessage,
    Employee,
    ExceptionTask,
    ExtractedData,
    FinancialTransaction,
    Invoice,
    KnowledgeBaseArticle,
    Notification,
    NotificationTemplate,
    Organisation,
    Payment,
    RolePolicy,
    SupportQuery,
    SystemSetting,
    TaxCase,
    TaxChallan,
    User,
    Workpaper,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def seed_database(db: Session) -> None:
    """Idempotent seed script for development/demo data. Clearly flagged with is_demo=True."""
    ensure_default_agents(db)

    # Role Policies
    role_descriptions = {
        "customer": "Personal profile, cases, document uploads, notifications, support, and service fee payments.",
        "support": "Handle customer queries, review enquiries, create cases, and coordinate communication.",
        "accountant": "Review assigned cases & documents, analyze bank statements, prepare workpapers, submit for CA review.",
        "ca": "Review workpapers, request corrections, and approve or reject cases prior to filing.",
        "operations_manager": "Case allocation, workload balancing, SLA monitoring, escalations, and operational reports.",
        "admin": "Manage users, employees, customers, cases, documents, AI agents, finance, reports, and settings.",
        "auditor": "Read-only access to immutable audit logs, security events, exceptions, and compliance evidence.",
        "super_admin": "Organisation-wide configuration, role policies, security controls, and multi-tenant management.",
    }
    for r in ROLES:
        if not db.query(RolePolicy).filter(RolePolicy.role == r).first():
            db.add(
                RolePolicy(
                    role=r,
                    label=ROLE_LABELS[r],
                    description=role_descriptions[r],
                    permissions=sorted(list(ROLE_PERMISSIONS[r])),
                )
            )
    db.commit()

    # Ensure idempotent seed of client proposal operational modules (even on existing DBs)
    _seed_operational_modules(db)

    # Ensure demo Operations Manager and Auditor users exist on existing DBs too
    _ensure_extra_role_users(db)

    # Check if already seeded
    if db.query(User).filter(User.email == "admin@arthiqon.ai").first():
        return

    # 1. Organisation
    org = Organisation(
        name="Arthiqon Advisory & Tax Associates",
        code="ARTHIQON-HQ",
        firm_registration_no="FRN-019482S",
        gstin="29AABCA4812M1Z5",
        email="ops@arthiqon.ai",
        phone="+91-80-4120-8800",
        city="Bengaluru",
        state="Karnataka",
        plan="enterprise",
        status="active",
        is_demo=True,
    )
    db.add(org)
    db.flush()

    # 2. Users (one+ for every role)
    demo_pw = hash_password("Arthiqon@2026")
    users_data = [
        ("Super Admin", "superadmin@arthiqon.ai", "+91-98450-10001", "super_admin", "SA"),
        ("Rohan Kulkarni", "admin@arthiqon.ai", "+91-98450-10002", "admin", "RK"),
        ("CA Meera Iyer", "ca@arthiqon.ai", "+91-98450-10003", "ca", "MI"),
        ("CA Vikram Deshmukh", "ca2@arthiqon.ai", "+91-98450-10004", "ca", "VD"),
        ("Ananya Sharma", "accountant@arthiqon.ai", "+91-98450-10005", "accountant", "AS"),
        ("Karthik Nair", "accountant2@arthiqon.ai", "+91-98450-10006", "accountant", "KN"),
        ("Priya Menon", "support@arthiqon.ai", "+91-98450-10007", "support", "PM"),
        ("Arjun Verma", "customer@arthiqon.ai", "+91-98801-20001", "customer", "AV"),
        ("Sneha Patel", "sneha.patel@example.com", "+91-98250-20002", "customer", "SP"),
        ("Rajesh Gupta", "rajesh.gupta@example.com", "+91-98111-20003", "customer", "RG"),
        ("Divya Krishnan", "divya.k@example.com", "+91-98400-20004", "customer", "DK"),
    ]
    user_map: dict[str, User] = {}
    for name, email, phone, role, initials in users_data:
        u = User(
            org_id=org.id,
            full_name=name,
            email=email,
            phone=phone,
            password_hash=demo_pw,
            role=role,
            status="active",
            email_verified=True,
            avatar_initials=initials,
            is_demo=True,
            last_login_at=utcnow() - timedelta(hours=2),
        )
        db.add(u)
        db.flush()
        user_map[email] = u

    # 3. Employees
    emp_ca1 = Employee(
        user_id=user_map["ca@arthiqon.ai"].id,
        org_id=org.id,
        employee_code="EMP-CA-001",
        department="Direct Tax & Assurance",
        designation="Senior Partner CA",
        icai_membership_no="ICAI-228419",
        specialization="ITR Review, Capital Gains & Scrutiny",
        max_capacity=25,
        is_demo=True,
    )
    emp_ca2 = Employee(
        user_id=user_map["ca2@arthiqon.ai"].id,
        org_id=org.id,
        employee_code="EMP-CA-002",
        department="Corporate & Tax Advisory",
        designation="Chartered Accountant",
        icai_membership_no="ICAI-234910",
        specialization="Business Tax & GST Reconciliation",
        max_capacity=20,
        is_demo=True,
    )
    emp_acc1 = Employee(
        user_id=user_map["accountant@arthiqon.ai"].id,
        org_id=org.id,
        employee_code="EMP-ACC-001",
        department="Direct Tax",
        designation="Senior Tax Accountant",
        specialization="Salaried ITR & TDS Reconciliation",
        max_capacity=18,
        is_demo=True,
    )
    emp_acc2 = Employee(
        user_id=user_map["accountant2@arthiqon.ai"].id,
        org_id=org.id,
        employee_code="EMP-ACC-002",
        department="Capital Gains & Advisory",
        designation="Tax Accountant",
        specialization="Bank Statement & Capital Gains",
        max_capacity=18,
        is_demo=True,
    )
    emp_sup = Employee(
        user_id=user_map["support@arthiqon.ai"].id,
        org_id=org.id,
        employee_code="EMP-SUP-001",
        department="Client Relations",
        designation="Support Executive",
        specialization="Onboarding & Document Follow-up",
        max_capacity=40,
        is_demo=True,
    )
    db.add_all([emp_ca1, emp_ca2, emp_acc1, emp_acc2, emp_sup])
    db.flush()

    # 4. Customers
    c1 = Customer(
        user_id=user_map["customer@arthiqon.ai"].id,
        org_id=org.id,
        customer_code="CUST-1001",
        pan_number="ABCDE1234F",
        aadhaar_last4="4821",
        date_of_birth="1991-06-15",
        taxpayer_type="Individual - Salaried",
        address="42 Indiranagar 100 Feet Road",
        city="Bengaluru",
        state="Karnataka",
        pincode="560038",
        employer_name="Infosys Technologies Ltd",
        preferred_regime="new",
        consent_accepted=True,
        consent_timestamp=utcnow() - timedelta(days=20),
        assigned_accountant_id=emp_acc1.id,
        is_demo=True,
    )
    c2 = Customer(
        user_id=user_map["sneha.patel@example.com"].id,
        org_id=org.id,
        customer_code="CUST-1002",
        pan_number="FGHIJ5678K",
        aadhaar_last4="9104",
        date_of_birth="1988-11-02",
        taxpayer_type="Individual - Capital Gains",
        address="18 Navrangpura",
        city="Ahmedabad",
        state="Gujarat",
        pincode="380009",
        employer_name="Horizon FinTech Pvt Ltd",
        preferred_regime="old",
        consent_accepted=True,
        consent_timestamp=utcnow() - timedelta(days=18),
        assigned_accountant_id=emp_acc2.id,
        is_demo=True,
    )
    c3 = Customer(
        user_id=user_map["rajesh.gupta@example.com"].id,
        org_id=org.id,
        customer_code="CUST-1003",
        pan_number="KLMNO9012P",
        aadhaar_last4="3372",
        date_of_birth="1982-03-21",
        taxpayer_type="Business / Proprietor",
        address="77 Connaught Place",
        city="New Delhi",
        state="Delhi",
        pincode="110001",
        employer_name="Gupta Exports & Trading",
        preferred_regime="old",
        consent_accepted=True,
        consent_timestamp=utcnow() - timedelta(days=35),
        assigned_accountant_id=emp_acc1.id,
        is_demo=True,
    )
    c4 = Customer(
        user_id=user_map["divya.k@example.com"].id,
        org_id=org.id,
        customer_code="CUST-1004",
        pan_number="PQRST3456U",
        aadhaar_last4="6650",
        date_of_birth="1994-09-08",
        taxpayer_type="Individual - Salaried",
        address="12 Adyar",
        city="Chennai",
        state="Tamil Nadu",
        pincode="600020",
        employer_name="Apex Cloud Systems",
        preferred_regime="new",
        consent_accepted=True,
        consent_timestamp=utcnow() - timedelta(days=12),
        assigned_accountant_id=emp_acc2.id,
        is_demo=True,
    )
    db.add_all([c1, c2, c3, c4])
    db.flush()

    # 5. Tax Cases
    default_checklist = [
        {"label": "Verify PAN & Personal Details", "done": True},
        {"label": "Validate Form 16 / Income Proofs", "done": True},
        {"label": "Reconcile AIS & Form 26AS", "done": False},
        {"label": "Review AI Bank Statement Categorization", "done": False},
        {"label": "Prepare Draft Computation Workpaper", "done": False},
    ]
    case1 = TaxCase(
        case_number="AQ-2026-1001",
        org_id=org.id,
        customer_id=c1.id,
        assigned_accountant_id=emp_acc1.id,
        assigned_ca_id=emp_ca1.id,
        title="ITR-1 Salaried Filing — Arjun Verma",
        service_type="ITR-1 Filing",
        assessment_year="AY 2026-27",
        status="pending_ca_review",
        priority="high",
        progress_percent=85,
        service_fee=2499.0,
        due_date=utcnow() + timedelta(days=4),
        description="Annual salaried return including savings interest, FD interest, and Section 80C/80D verification.",
        ai_summary="Form 16, AIS, and HDFC Bank Statement indexed. Salary INR 18,40,000, Interest INR 64,500. Recommended New Regime saves approx. INR 28,600.",
        checklist=[
            {"label": "Verify PAN & Personal Details", "done": True},
            {"label": "Validate Form 16 / Income Proofs", "done": True},
            {"label": "Reconcile AIS & Form 26AS", "done": True},
            {"label": "Review AI Bank Statement Categorization", "done": True},
            {"label": "Prepare Draft Computation Workpaper", "done": True},
        ],
        is_demo=True,
    )
    case2 = TaxCase(
        case_number="AQ-2026-1002",
        org_id=org.id,
        customer_id=c2.id,
        assigned_accountant_id=emp_acc2.id,
        assigned_ca_id=emp_ca1.id,
        title="ITR-2 Capital Gains & Salary — Sneha Patel",
        service_type="ITR-2 Capital Gains",
        assessment_year="AY 2026-27",
        status="in_progress",
        priority="high",
        progress_percent=55,
        service_fee=4999.0,
        due_date=utcnow() + timedelta(days=7),
        description="Salaried income with listed equity STCG/LTCG statements and mutual fund redemptions.",
        ai_summary="Capital gains statement uploaded. Pending final Form 26AS verification for dividend TDS mismatch check.",
        checklist=default_checklist,
        is_demo=True,
    )
    case3 = TaxCase(
        case_number="AQ-2026-1003",
        org_id=org.id,
        customer_id=c3.id,
        assigned_accountant_id=emp_acc1.id,
        assigned_ca_id=emp_ca2.id,
        title="ITR-3 Business Return — Rajesh Gupta",
        service_type="ITR-3 Business",
        assessment_year="AY 2026-27",
        status="doc_pending",
        priority="urgent",
        progress_percent=25,
        service_fee=8999.0,
        due_date=utcnow() - timedelta(days=1),  # Overdue demo case
        description="Proprietorship business return requiring audited P&L, balance sheet, and current account bank statements.",
        ai_summary="ESCALATION RECOMMENDED: Due date passed 1 day ago with pending current account statement.",
        checklist=[
            {"label": "Verify PAN & GSTIN", "done": True},
            {"label": "Collect Full Year Bank Statement", "done": False},
            {"label": "Reconcile Sales & TDS", "done": False},
        ],
        is_demo=True,
    )
    case4 = TaxCase(
        case_number="AQ-2026-1004",
        org_id=org.id,
        customer_id=c4.id,
        assigned_accountant_id=emp_acc2.id,
        assigned_ca_id=emp_ca1.id,
        title="ITR-1 Salaried Return — Divya Krishnan",
        service_type="ITR-1 Filing",
        assessment_year="AY 2026-27",
        status="approved",
        priority="medium",
        progress_percent=100,
        service_fee=2499.0,
        due_date=utcnow() + timedelta(days=15),
        description="Standard salaried return approved by CA partner.",
        ai_summary="All documents verified. CA approved computation under New Tax Regime.",
        checklist=[
            {"label": "Verify PAN & Personal Details", "done": True},
            {"label": "Validate Form 16", "done": True},
            {"label": "CA Approval Completed", "done": True},
        ],
        is_demo=True,
    )
    case5 = TaxCase(
        case_number="AQ-2025-0912",
        org_id=org.id,
        customer_id=c1.id,
        assigned_accountant_id=emp_acc1.id,
        assigned_ca_id=emp_ca1.id,
        title="ITR-1 Salaried Filing — Arjun Verma (Prior Year)",
        service_type="ITR-1 Filing",
        assessment_year="AY 2025-26",
        status="completed",
        priority="low",
        progress_percent=100,
        service_fee=1999.0,
        due_date=utcnow() - timedelta(days=260),
        description="Prior year completed return used for historical comparison.",
        ai_summary="Prior year filing completed. Gross salary INR 16,10,000.",
        checklist=[{"label": "Completed & Archived", "done": True}],
        is_demo=True,
    )
    db.add_all([case1, case2, case3, case4, case5])
    db.flush()

    # Timelines
    db.add_all([
        CaseTimeline(case_id=case1.id, actor_name="Arjun Verma", actor_role="customer", event_type="case_created", message="Service request AQ-2026-1001 created for AY 2026-27."),
        CaseTimeline(case_id=case1.id, actor_name="ARTHIQON AI Orchestrator", actor_role="ai_orchestrator", event_type="ai_pipeline_completed", message="Extracted Form 16, AIS, and analyzed 8 bank transactions."),
        CaseTimeline(case_id=case1.id, actor_name="Ananya Sharma", actor_role="accountant", event_type="submitted_for_ca", message="Draft workpaper verified and submitted to CA Meera Iyer for review."),
        CaseTimeline(case_id=case2.id, actor_name="Sneha Patel", actor_role="customer", event_type="case_created", message="Created ITR-2 Capital Gains filing request."),
        CaseTimeline(case_id=case3.id, actor_name="Case Management Agent", actor_role="ai_orchestrator", event_type="escalation_flag", message="Flagged as overdue — awaiting current account bank statement."),
        CaseTimeline(case_id=case4.id, actor_name="CA Meera Iyer", actor_role="ca", event_type="approved", message="Reviewed and approved computation workpaper v1."),
    ])

    # Notes & Clarifications
    db.add(CaseNote(case_id=case1.id, author_id=user_map["accountant@arthiqon.ai"].id, author_name="Ananya Sharma", author_role="accountant", content="Reconciled TDS from Form 16 Part A with 26AS. Difference is INR 0. Ready for CA approval.", is_internal=True))
    db.add(ClarificationRequest(case_id=case2.id, requested_by_name="Karthik Nair", requested_by_role="accountant", question="Please confirm whether the Zerodha dividend of INR 14,200 matches your bank credit on 18 Jan.", status="open"))

    # 6. Documents & Extracted Data
    d1 = Document(customer_id=c1.id, case_id=case1.id, uploaded_by_id=user_map["customer@arthiqon.ai"].id, original_filename="Form16_ArjunVerma_AY2026_27.pdf", stored_filename="demo_form16_c1.pdf", storage_path="demo://form16_c1.pdf", content_type="application/pdf", file_size_bytes=284512, sha256_hash="a1b2c3d4e5f60001", category="Form 16", assessment_year="AY 2026-27", status="verified", processing_status="completed", page_count=4, is_demo=True)
    d2 = Document(customer_id=c1.id, case_id=case1.id, uploaded_by_id=user_map["customer@arthiqon.ai"].id, original_filename="HDFC_Bank_Statement_FY25_26.csv", stored_filename="demo_bank_c1.csv", storage_path="demo://bank_c1.csv", content_type="text/csv", file_size_bytes=48210, sha256_hash="a1b2c3d4e5f60002", category="Bank Statement", assessment_year="AY 2026-27", status="processed", processing_status="completed", page_count=1, is_demo=True)
    d3 = Document(customer_id=c1.id, case_id=case1.id, uploaded_by_id=user_map["customer@arthiqon.ai"].id, original_filename="AIS_Statement_AY2026_27.pdf", stored_filename="demo_ais_c1.pdf", storage_path="demo://ais_c1.pdf", content_type="application/pdf", file_size_bytes=192440, sha256_hash="a1b2c3d4e5f60003", category="AIS", assessment_year="AY 2026-27", status="processed", processing_status="completed", page_count=3, is_demo=True)
    d4 = Document(customer_id=c2.id, case_id=case2.id, uploaded_by_id=user_map["sneha.patel@example.com"].id, original_filename="Zerodha_Capital_Gains_FY25_26.xlsx", stored_filename="demo_cg_c2.xlsx", storage_path="demo://cg_c2.xlsx", content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", file_size_bytes=92104, sha256_hash="a1b2c3d4e5f60004", category="Capital Gains", assessment_year="AY 2026-27", status="processed", processing_status="completed", page_count=2, is_demo=True)
    db.add_all([d1, d2, d3, d4])
    db.flush()

    db.add(ExtractedData(
        document_id=d1.id, case_id=case1.id, detected_doc_type="Form 16",
        summary="Classified as Form 16 (4 pages). Salary and TDS figures extracted cleanly.",
        fields={"pan_masked": "AB*****34F", "deductor_tan": "BLRI04821A", "assessment_year": "AY 2026-27", "gross_salary": "18,40,000", "tds_deducted": "2,12,400"},
        missing_fields=[], source_references=[{"field": "gross_salary", "page": 2, "snippet": "Gross Salary u/s 17(1): INR 18,40,000"}, {"field": "tds_deducted", "page": 1, "snippet": "Total Tax Deducted: INR 2,12,400"}],
        confidence=0.94, engine_mode="deterministic", reviewed_by_name="Ananya Sharma", is_verified=True,
    ))
    db.add(ExtractedData(
        document_id=d3.id, case_id=case1.id, detected_doc_type="AIS",
        summary="AIS summary shows savings interest INR 24,500 and FD interest INR 40,000.",
        fields={"pan_masked": "AB*****34F", "assessment_year": "AY 2026-27", "interest_income": "64,500"},
        missing_fields=[], source_references=[{"field": "interest_income", "page": 2, "snippet": "SFT-016 Interest Income Reported: INR 64,500"}],
        confidence=0.89, engine_mode="deterministic",
    ))

    # 7. Financial Transactions
    txns = [
        FinancialTransaction(customer_id=c1.id, case_id=case1.id, document_id=d2.id, assessment_year="AY 2026-27", txn_date="2025-04-30", description="NEFT SALARY INFOSYS TECHNOLOGIES", reference_no="UTR991001", amount=153333.0, txn_type="credit", category="Salary", ai_suggested_category="Salary", confidence=0.96, is_verified=True, is_demo=True),
        FinancialTransaction(customer_id=c1.id, case_id=case1.id, document_id=d2.id, assessment_year="AY 2026-27", txn_date="2025-06-30", description="HDFC SAVINGS INTEREST CREDIT", reference_no="INT202506", amount=12400.0, txn_type="credit", category="Interest", ai_suggested_category="Interest", confidence=0.92, is_verified=True, is_demo=True),
        FinancialTransaction(customer_id=c1.id, case_id=case1.id, document_id=d2.id, assessment_year="AY 2026-27", txn_date="2025-09-15", description="FD MATURITY INTEREST CREDIT", reference_no="FDINT8821", amount=40000.0, txn_type="credit", category="Interest", ai_suggested_category="Interest", confidence=0.91, is_verified=True, is_demo=True),
        FinancialTransaction(customer_id=c1.id, case_id=case1.id, document_id=d2.id, assessment_year="AY 2026-27", txn_date="2025-10-12", description="PPF DEPOSIT SBI CONTRIBUTION", reference_no="PPF44012", amount=150000.0, txn_type="debit", category="Investment", ai_suggested_category="Investment", confidence=0.89, is_demo=True),
        FinancialTransaction(customer_id=c1.id, case_id=case1.id, document_id=d2.id, assessment_year="AY 2026-27", txn_date="2025-11-05", description="EQUITY DIVIDEND CREDIT TCS", reference_no="DIV77129", amount=8500.0, txn_type="credit", category="Dividend", ai_suggested_category="Dividend", confidence=0.90, is_demo=True),
        FinancialTransaction(customer_id=c1.id, case_id=case1.id, document_id=d2.id, assessment_year="AY 2026-27", txn_date="2025-12-19", description="LARGE NEFT TRANSFER UNKNOWN PARTY", reference_no="NEFT55102", amount=275000.0, txn_type="credit", category="Unclassified", ai_suggested_category="Unclassified", confidence=0.48, is_unusual=True, is_unmatched=True, is_demo=True),
        FinancialTransaction(customer_id=c1.id, case_id=case1.id, document_id=d2.id, assessment_year="AY 2026-27", txn_date="2026-01-20", description="SELF TRANSFER OWN ICICI ACCOUNT", reference_no="OWN12009", amount=65000.0, txn_type="debit", category="Transfer", ai_suggested_category="Transfer", confidence=0.85, is_demo=True),
        FinancialTransaction(customer_id=c2.id, case_id=case2.id, document_id=d4.id, assessment_year="AY 2026-27", txn_date="2026-01-18", description="ZERODHA DIVIDEND CREDIT", reference_no="ZDV88910", amount=14200.0, txn_type="credit", category="Dividend", ai_suggested_category="Dividend", confidence=0.88, is_unmatched=True, is_demo=True),
    ]
    db.add_all(txns)

    # 8. Workpapers (including prior year for Historical Comparison!)
    wp_prev = Workpaper(
        case_id=case5.id, customer_id=c1.id, assessment_year="AY 2025-26",
        title="Final Computation — AQ-2025-0912 (v1)", version=1, status="approved",
        gross_salary=1610000.0, interest_income=38000.0, other_income=4200.0, total_income=1652200.0,
        deductions_80c_80d=150000.0, tds_claimed=182000.0, estimated_tax_old=264000.0, estimated_tax_new=185400.0,
        recommended_regime="new", missing_items=[], summary="Prior year approved filing for Arjun Verma.",
        prepared_by_name="Ananya Sharma", ai_generated=False,
    )
    wp_curr = Workpaper(
        case_id=case1.id, customer_id=c1.id, assessment_year="AY 2026-27",
        title="Draft Computation — AQ-2026-1001 (v1)", version=1, status="ready_for_review",
        gross_salary=1840000.0, interest_income=64500.0, other_income=8500.0, total_income=1913000.0,
        deductions_80c_80d=175000.0, tds_claimed=212400.0, estimated_tax_old=326560.0, estimated_tax_new=174616.0,
        recommended_regime="new", missing_items=["Confirm INR 2,75,000 NEFT credit source"],
        summary="New Regime estimated tax is lower than Old Regime based on current deductions. Pending CA Meera Iyer review.",
        prepared_by_name="Ananya Sharma + Tax Workpaper Assistant", ai_generated=True,
    )
    db.add_all([wp_prev, wp_curr])
    db.flush()

    # 9. Approval Record for case 4
    db.add(ApprovalRecord(
        case_id=case4.id, reviewer_id=user_map["ca@arthiqon.ai"].id,
        reviewer_name="CA Meera Iyer", reviewer_role="ca", decision="approved",
        comments="Verified Form 16, AIS, and bank statement interest reconciliation. Approved for authorized filing workflow.",
    ))

    # 10. Support Queries & Emails
    db.add_all([
        SupportQuery(ticket_number="TKT-3001", customer_id=c1.id, case_id=case1.id, subject="When will my ITR-1 be ready for approval?", message="I uploaded Form 16 and bank statement yesterday. Could you share an update?", category="case_status", detected_intent="case_status_enquiry", priority="medium", status="in_progress", ai_response="Case AQ-2026-1001 is currently at 85% progress and awaiting CA review.", assigned_to_name="Priya Menon"),
        SupportQuery(ticket_number="TKT-3002", customer_id=c3.id, case_id=case3.id, subject="Need checklist for business bank statements", message="Which months of current account statement are required for ITR-3?", category="documents", detected_intent="document_submission_help", priority="high", status="open", ai_response="Please upload statements covering April 2025 through March 2026 in CSV, Excel, or PDF format.", assigned_to_name="Priya Menon", needs_human=True),
    ])

    db.add_all([
        EmailMessage(direction="inbound", provider="demo", sender="customer@arthiqon.ai", recipient="ops@arthiqon.ai", subject="Attached Form 16 for AY 2026-27", body="Hi team, I have uploaded my Form 16 and HDFC bank statement. Please proceed with my ITR-1 filing.", classification="Document Submission", matched_customer_id=c1.id, matched_case_id=case1.id, suggested_draft="Dear Arjun Verma,\n\nWe confirm receipt of your Form 16 and HDFC bank statement for Case AQ-2026-1001.\n\nWarm regards,\nARTHIQON AI Operations Desk", status="received"),
        EmailMessage(direction="inbound", provider="demo", sender="rajesh.gupta@example.com", recipient="ops@arthiqon.ai", subject="Follow up on ITR-3 deadline", body="Can we schedule a call regarding pending documents for Gupta Exports?", classification="Follow-up", matched_customer_id=c3.id, matched_case_id=case3.id, suggested_draft="Dear Rajesh Gupta,\n\nThank you for following up on Case AQ-2026-1003. Our team will reach out today to coordinate the pending bank statement.\n\nWarm regards,\nARTHIQON AI Operations Desk", status="received"),
    ])

    # 11. Invoices & Payments (strictly separated from govt tax challans)
    inv1 = Invoice(invoice_number="INV-AQ-2026-001", customer_id=c1.id, case_id=case1.id, fee_category="professional_service_fee", description="ITR-1 Professional Filing Fee — AY 2026-27", subtotal=2499.0, gst_amount=449.82, total_amount=2948.82, status="paid", due_date=utcnow() + timedelta(days=5), is_demo=True)
    inv2 = Invoice(invoice_number="INV-AQ-2026-002", customer_id=c2.id, case_id=case2.id, fee_category="professional_service_fee", description="ITR-2 Capital Gains Advisory Fee — AY 2026-27", subtotal=4999.0, gst_amount=899.82, total_amount=5898.82, status="pending", due_date=utcnow() + timedelta(days=7), is_demo=True)
    inv3 = Invoice(invoice_number="INV-AQ-2026-003", customer_id=c3.id, case_id=case3.id, fee_category="professional_service_fee", description="ITR-3 Business Return Filing Fee — AY 2026-27", subtotal=8999.0, gst_amount=1619.82, total_amount=10618.82, status="overdue", due_date=utcnow() - timedelta(days=2), is_demo=True)
    inv4 = Invoice(invoice_number="INV-AQ-2026-004", customer_id=c4.id, case_id=case4.id, fee_category="professional_service_fee", description="ITR-1 Professional Filing Fee — AY 2026-27", subtotal=2499.0, gst_amount=449.82, total_amount=2948.82, status="paid", due_date=utcnow() - timedelta(days=10), is_demo=True)
    db.add_all([inv1, inv2, inv3, inv4])
    db.flush()

    db.add_all([
        Payment(receipt_number="RCP-AQ-2026-001", invoice_id=inv1.id, customer_id=c1.id, case_id=case1.id, payment_type="professional_service_fee", amount=2948.82, method="UPI (Test Mode)", gateway_mode="test", gateway_ref="test_pay_991028", status="completed", paid_at=utcnow() - timedelta(days=3), is_demo=True),
        Payment(receipt_number="RCP-AQ-2026-002", invoice_id=inv4.id, customer_id=c4.id, case_id=case4.id, payment_type="professional_service_fee", amount=2948.82, method="NetBanking (Test Mode)", gateway_mode="test", gateway_ref="test_pay_990814", status="completed", paid_at=utcnow() - timedelta(days=11), is_demo=True),
    ])

    # 12. Notification Templates & Notifications
    db.add_all([
        NotificationTemplate(code="missing_doc_reminder", name="Missing Document Reminder", channel="email", subject="Action Required: Pending Documents for {{case_number}}", body="Dear {{customer_name}}, please upload the pending documents for {{case_number}} ({{assessment_year}}) to avoid filing delays."),
        NotificationTemplate(code="ca_approval_alert", name="CA Pending Approval Alert", channel="in_app", subject="Pending CA Review: {{case_number}}", body="Case {{case_number}} has been submitted by {{accountant_name}} and awaits your professional review."),
        NotificationTemplate(code="case_approved", name="Case Approved Update", channel="email", subject="Computation Approved for {{case_number}}", body="Dear {{customer_name}}, your computation workpaper for {{case_number}} has been reviewed and approved by our CA."),
    ])
    db.add_all([
        Notification(user_id=user_map["customer@arthiqon.ai"].id, case_id=case1.id, channel="in_app", title="Workpaper Ready for CA Review", message="Your ITR-1 draft computation for AQ-2026-1001 has been forwarded to CA Meera Iyer.", category="info", delivery_status="delivered"),
        Notification(user_id=user_map["ca@arthiqon.ai"].id, case_id=case1.id, channel="in_app", title="Pending Approval: AQ-2026-1001", message="Ananya Sharma submitted Arjun Verma's AY 2026-27 workpaper for your review.", category="approval", delivery_status="delivered"),
        Notification(user_id=user_map["admin@arthiqon.ai"].id, case_id=case3.id, channel="in_app", title="Overdue Case Alert: AQ-2026-1003", message="Case AQ-2026-1003 (Rajesh Gupta) crossed its due date with pending documents.", category="alert", delivery_status="delivered"),
    ])

    # 13. Seeded Agent Executions & Tasks so Command Centre shows real history
    exec_seed = [
        ("pipe-demo-001", "document_intelligence", "document_to_ca_pipeline", 1, case1.id, d1.id, "completed", "deterministic", 142.5, {"filename": d1.original_filename}, {"detected_doc_type": "Form 16", "fields_extracted": 5, "confidence": 0.94}, False),
        ("pipe-demo-001", "financial_analysis", "document_to_ca_pipeline", 2, case1.id, d2.id, "awaiting_approval", "deterministic", 198.2, {"case_id": case1.id}, {"transactions_analyzed": 7, "unusual_flagged": 1, "unmatched_flagged": 1}, True),
        ("pipe-demo-001", "historical_comparison", "document_to_ca_pipeline", 3, case1.id, None, "completed", "deterministic", 64.1, {"customer_id": c1.id}, {"years_compared": ["AY 2025-26", "AY 2026-27"]}, False),
        ("pipe-demo-001", "tax_workpaper", "document_to_ca_pipeline", 4, case1.id, None, "awaiting_approval", "deterministic", 88.4, {"case_id": case1.id}, {"recommended_regime": "new", "total_income": 1913000.0}, True),
        ("run-demo-eia1", "email_intelligence", "single_agent", 1, case1.id, None, "completed", "deterministic", 31.8, {"subject": "Attached Form 16 for AY 2026-27"}, {"classification": "Document Submission"}, False),
    ]
    for rid, slug, pname, step, cid, did, st, mode, lat, inp, out, rev in exec_seed:
        db.add(AgentExecution(run_id=rid, agent_slug=slug, pipeline_name=pname, step_order=step, case_id=cid, document_id=did, triggered_by_name="Ananya Sharma", triggered_by_role="accountant", status=st, engine_mode=mode, input_summary=inp, output_summary=out, latency_ms=lat, requires_human_review=rev, completed_at=utcnow() - timedelta(hours=1)))
        cfg = db.query(AIAgentConfig).filter(AIAgentConfig.slug == slug).first()
        if cfg:
            cfg.total_executions = (cfg.total_executions or 0) + 1
            cfg.avg_latency_ms = lat
            cfg.last_run_at = utcnow() - timedelta(hours=1)

    db.add_all([
        AgentTask(title="Verify INR 2,75,000 NEFT credit in Case AQ-2026-1001", task_type="financial_review", agent_slug="financial_analysis", case_id=case1.id, assigned_to_user_id=user_map["accountant@arthiqon.ai"].id, priority="high", status="in_progress"),
        AgentTask(title="Collect FY25-26 current account statement for Rajesh Gupta", task_type="document_followup", agent_slug="notification", case_id=case3.id, assigned_to_user_id=user_map["support@arthiqon.ai"].id, priority="urgent", status="pending"),
        AgentTask(title="CA Partner Final Approval for AQ-2026-1001", task_type="ca_approval", agent_slug="tax_workpaper", case_id=case1.id, assigned_to_user_id=user_map["ca@arthiqon.ai"].id, priority="high", status="pending"),
    ])

    # 14. System Settings
    settings_seed = [
        ("branding", "app_name", "ARTHIQON AI", "Official platform name", False),
        ("branding", "tagline", "Think Smarter. Process Faster. Operate Better.", "Brand tagline", False),
        ("branding", "default_theme", "light", "Default theme mode", False),
        ("branding", "default_accent", "blue", "Default accent color", False),
        ("tax", "current_assessment_year", "AY 2026-27", "Default active assessment year", False),
        ("tax", "supported_services", ["ITR-1 Filing", "ITR-2 Capital Gains", "ITR-3 Business", "ITR-4 Presumptive", "TDS Reconciliation", "Tax Notice Response"], "Available service offerings", False),
        ("ai", "ai_provider", "ollama", "Primary AI provider (ollama or openai)", False),
        ("ai", "ollama_base_url", "http://localhost:11434", "Ollama API base URL", False),
        ("ai", "ollama_model", "llama3.2", "Configured Ollama model", False),
        ("uploads", "max_upload_mb", 15, "Max file upload size in MB", False),
        ("notifications", "email_provider", "demo", "Email provider (demo, gmail, ms_graph, smtp)", False),
        ("notifications", "sms_provider", "demo", "SMS provider (demo or configured gateway)", False),
        ("payments", "payment_mode", "test", "Payment mode (test or live)", False),
        ("security", "otp_simulation_mode", True, "Use local simulated OTPs in development", False),
        ("security", "pan_masking_enabled", True, "Mask PAN numbers across portals", False),
        ("security", "session_timeout_minutes", 720, "JWT session expiration window", False),
    ]
    for cat, k, v, desc, sec in settings_seed:
        db.add(SystemSetting(category=cat, key=k, value=v, description=desc, is_secret=sec))

    # 15. Initial Immutable Audit Log entries
    db.add_all([
        AuditLog(user_id=user_map["superadmin@arthiqon.ai"].id, user_email="superadmin@arthiqon.ai", user_role="super_admin", action="system_initialized", entity_type="organisation", entity_id=str(org.id), details={"note": "ARTHIQON AI demo environment seeded"}),
        AuditLog(user_id=user_map["ca@arthiqon.ai"].id, user_email="ca@arthiqon.ai", user_role="ca", action="ca_case_approved", entity_type="tax_case", entity_id=str(case4.id), case_id=case4.id, details={"case_number": case4.case_number, "decision": "approved"}),
        AuditLog(user_id=user_map["accountant@arthiqon.ai"].id, user_email="accountant@arthiqon.ai", user_role="accountant", action="workpaper_submitted", entity_type="workpaper", entity_id=str(wp_curr.id), case_id=case1.id, details={"case_number": case1.case_number}),
    ])
    db.commit()
    _seed_operational_modules(db)
    _ensure_extra_role_users(db)


def _ensure_extra_role_users(db: Session) -> None:
    """Ensure Operations Manager and Security/Auditor demo accounts exist."""
    org = db.query(Organisation).first()
    if not org:
        return
    demo_pw = hash_password("Arthiqon@2026")
    extras = [
        ("Siddharth Rao", "ops@arthiqon.ai", "+91-98450-10008", "operations_manager", "SR"),
        ("Neha Deshpande", "auditor@arthiqon.ai", "+91-98450-10009", "auditor", "ND"),
    ]
    for name, email, phone, role, initials in extras:
        if not db.query(User).filter(User.email == email).first():
            db.add(
                User(
                    org_id=org.id,
                    full_name=name,
                    email=email,
                    phone=phone,
                    password_hash=demo_pw,
                    role=role,
                    status="active",
                    email_verified=True,
                    avatar_initials=initials,
                    is_demo=True,
                )
            )
    db.commit()


def _seed_operational_modules(db: Session) -> None:
    """Idempotently seed dynamic checklists, approved KB articles, sample tax challans, and exception tasks."""
    if db.query(ChecklistTemplate).count() == 0:
        templates = [
            ("ITR-1 Filing", [
                {"code": "F16", "label": "Form 16 (Part A & B)", "category": "Form 16", "required": True},
                {"code": "AIS", "label": "Annual Information Statement (AIS)", "category": "AIS", "required": True},
                {"code": "26AS", "label": "Form 26AS Tax Credit Statement", "category": "Form 26AS", "required": True},
                {"code": "BANK", "label": "Bank Statements (All Active Accounts)", "category": "Bank Statement", "required": True},
                {"code": "INV", "label": "80C / 80D Investment Proofs (Old Regime)", "category": "Investment Proof", "required": False},
                {"code": "RENT", "label": "Rent Receipts / HRA Proof", "category": "Rent Receipt", "required": False},
            ]),
            ("ITR-2 Capital Gains", [
                {"code": "F16", "label": "Form 16 (Part A & B)", "category": "Form 16", "required": True},
                {"code": "CG", "label": "Capital Gains Statement (Broker/CAMS/KFintech)", "category": "Capital Gains", "required": True},
                {"code": "AIS", "label": "Annual Information Statement (AIS)", "category": "AIS", "required": True},
                {"code": "26AS", "label": "Form 26AS Tax Credit Statement", "category": "Form 26AS", "required": True},
                {"code": "BANK", "label": "Bank Statements", "category": "Bank Statement", "required": True},
            ]),
            ("ITR-3 Business", [
                {"code": "BANK", "label": "Business & Personal Bank Statements", "category": "Bank Statement", "required": True},
                {"code": "AIS", "label": "Annual Information Statement (AIS)", "category": "AIS", "required": True},
                {"code": "26AS", "label": "Form 26AS", "category": "Form 26AS", "required": True},
                {"code": "CHALLAN", "label": "Advance Tax / Self-Assessment Challans", "category": "Tax Challan", "required": False},
            ]),
            ("ITR-4 Presumptive", [
                {"code": "BANK", "label": "Bank Statements", "category": "Bank Statement", "required": True},
                {"code": "AIS", "label": "Annual Information Statement (AIS)", "category": "AIS", "required": True},
                {"code": "26AS", "label": "Form 26AS", "category": "Form 26AS", "required": True},
            ]),
            ("TDS Reconciliation", [
                {"code": "26AS", "label": "Form 26AS", "category": "Form 26AS", "required": True},
                {"code": "F16", "label": "Form 16 / Form 16A Certificates", "category": "Form 16", "required": True},
                {"code": "CHALLAN", "label": "TDS Deposit Challans", "category": "Tax Challan", "required": False},
            ]),
            ("Tax Notice Response", [
                {"code": "AIS", "label": "AIS / Relevant Notice Copy", "category": "Other", "required": True},
                {"code": "26AS", "label": "Form 26AS", "category": "Form 26AS", "required": True},
                {"code": "BANK", "label": "Supporting Bank Statements", "category": "Bank Statement", "required": True},
            ]),
        ]
        for svc, items in templates:
            db.add(ChecklistTemplate(service_type=svc, assessment_year="AY 2026-27", version=1, items=items, is_active=True))
        db.commit()

    if db.query(KnowledgeBaseArticle).count() == 0:
        kb_items = [
            ("Required Documents for ITR-1 Salaried Filing", "documents", "Upload Form 16 (Part A & B), AIS, Form 26AS, and bank statements for all active accounts. For Old Regime claims, also attach Section 80C/80D investment proofs and rent receipts.", ["itr-1", "form 16", "ais", "26as", "documents"]),
            ("Difference Between Service Fees and Tax Challans", "billing", "ARTHIQON AI keeps professional CA firm service fee invoices strictly separate from government income tax challans (Challan 280 / Advance Tax / Self-Assessment Tax). Never confuse firm fees with tax due.", ["payment", "challan", "fee", "invoice", "billing"]),
            ("How CA Review and Filing Approval Work", "workflow", "AI extracts documents and prepares draft workpapers only. An accountant verifies all suggestions and submits the case to a qualified Chartered Accountant (CA). Filing is performed only after explicit CA sign-off.", ["ca", "approval", "filing", "workflow"]),
            ("Responding to Income Tax Notices (143(1) / 139(9))", "notice", "Tax notices and mismatch disputes require qualified human CA review and cannot be resolved automatically by AI. Upload the notice PDF and Form 26AS so our team can escalate your case to a CA partner.", ["notice", "143", "139", "dispute", "urgent"]),
            ("Tracking Your Income Tax Refund Status", "refund", "Refund milestones are updated on your case page once verified from authorized sources. ARTHIQON AI never collects your Income Tax e-filing portal password or OTP.", ["refund", "status", "password", "otp"]),
        ]
        for title, cat, content, tags in kb_items:
            db.add(KnowledgeBaseArticle(title=title, category=cat, content=content, tags=tags, version=1, is_approved=True))
        db.commit()

    if db.query(TaxChallan).count() == 0:
        first_case = db.query(TaxCase).first()
        if first_case:
            db.add(
                TaxChallan(
                    customer_id=first_case.customer_id,
                    case_id=first_case.id,
                    challan_type="Self-Assessment Tax",
                    assessment_year=first_case.assessment_year,
                    bsr_code="0510308",
                    cin_number="26071500048291",
                    amount=12450.0,
                    status="verified",
                    paid_date="2026-07-15",
                    notes="Sample government tax challan — kept separate from firm service fee invoice.",
                    is_demo=True,
                )
            )
            db.commit()

    if db.query(ExceptionTask).count() == 0:
        first_case = db.query(TaxCase).first()
        if first_case:
            db.add(
                ExceptionTask(
                    exception_type="low_ai_confidence",
                    severity="medium",
                    status="open",
                    title="Verify large NEFT credit flagged by Financial Analysis",
                    reason="Single credit exceeded threshold and requires customer explanation or supporting proof before CA sign-off.",
                    source_entity="tax_case",
                    source_id=str(first_case.id),
                    case_id=first_case.id,
                    customer_id=first_case.customer_id,
                    assigned_to_name="Ananya Sharma",
                )
            )
            db.commit()
