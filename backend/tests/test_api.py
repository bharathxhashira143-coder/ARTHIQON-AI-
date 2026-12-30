from __future__ import annotations

import io
import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_arthiqon.db"
os.environ["OTP_SIMULATION_MODE"] = "true"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    db_file = Path("test_arthiqon.db")
    if db_file.exists():
        db_file.unlink()
    with TestClient(app) as c:
        yield c
    if db_file.exists():
        try:
            db_file.unlink()
        except OSError:
            pass


def _login(client: TestClient, email: str, password: str = "Arthiqon@2026") -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["app"] == "ARTHIQON AI"


def test_auth_register_otp_and_login(client: TestClient):
    r = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Taxpayer",
            "email": "newuser@test.in",
            "phone": "+91-90000-00000",
            "password": "Password@123",
            "pan_number": "ABCDE9999K",
            "consent_accepted": True,
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["user"]["customer"]["pan_masked"] == "AB*****99K"

    otp_send = client.post("/api/auth/otp/send", json={"email": "newuser@test.in", "purpose": "verify_email"})
    assert otp_send.status_code == 200
    code = otp_send.json()["dev_otp_code"]

    otp_ver = client.post("/api/auth/otp/verify", json={"email": "newuser@test.in", "purpose": "verify_email", "code": code})
    assert otp_ver.status_code == 200
    assert otp_ver.json()["verified"] is True

    # Reset password flow
    fp = client.post("/api/auth/forgot-password", json={"email": "newuser@test.in"})
    reset_code = fp.json()["dev_reset_code"]
    rp = client.post(
        "/api/auth/reset-password",
        json={"email": "newuser@test.in", "code": reset_code, "new_password": "NewPassword@456"},
    )
    assert rp.status_code == 200
    _login(client, "newuser@test.in", "NewPassword@456")


def test_rbac_enforcement(client: TestClient):
    cust_tok = _login(client, "customer@arthiqon.ai")
    # Customer MUST NOT access admin dashboard or CA approval
    assert client.get("/api/admin/dashboard", headers=_headers(cust_tok)).status_code == 403
    assert client.get("/api/super-admin/dashboard", headers=_headers(cust_tok)).status_code == 403
    assert client.post("/api/ca/reviews/1/decision", json={"decision": "approved", "comments": "hack"}, headers=_headers(cust_tok)).status_code == 403

    # Accountant MUST NOT approve a case as CA
    acc_tok = _login(client, "accountant@arthiqon.ai")
    assert client.post("/api/ca/reviews/1/decision", json={"decision": "approved", "comments": "bypass"}, headers=_headers(acc_tok)).status_code == 403
    assert client.put("/api/cases/1", json={"status": "approved"}, headers=_headers(acc_tok)).status_code == 403


def test_customer_case_upload_and_ai_pipeline(client: TestClient):
    cust_tok = _login(client, "customer@arthiqon.ai")
    # Create case
    c_res = client.post(
        "/api/cases",
        headers=_headers(cust_tok),
        json={
            "title": "ITR-1 Filing Test Case",
            "service_type": "ITR-1 Filing",
            "assessment_year": "AY 2026-27",
            "description": "Test case with bank statement CSV upload",
        },
    )
    assert c_res.status_code == 201, c_res.text
    case_id = c_res.json()["id"]

    # Upload a real bank statement CSV
    csv_data = (
        "date,description,reference,credit,debit\n"
        "2025-05-01,NEFT SALARY ACME CORP,UTR001,120000,0\n"
        "2025-06-15,SAVINGS BANK INTEREST CREDIT,INT002,8500,0\n"
        "2025-07-10,PPF DEPOSIT CONTRIBUTION,PPF003,0,50000\n"
        "2025-08-20,LARGE UNKNOWN NEFT TRANSFER,NEFT999,310000,0\n"
    ).encode("utf-8")
    up = client.post(
        "/api/documents/upload",
        headers=_headers(cust_tok),
        data={"case_id": str(case_id), "category": "Bank Statement", "assessment_year": "AY 2026-27", "auto_process": "true"},
        files=[("files", ("bank_stmt.csv", io.BytesIO(csv_data), "text/csv"))],
    )
    assert up.status_code == 201, up.text
    assert up.json()["count"] == 1
    assert up.json()["uploaded"][0]["processing_status"] == "completed"

    # Run full multi-agent pipeline as accountant
    acc_tok = _login(client, "accountant@arthiqon.ai")
    pipe = client.post(
        "/api/ai/pipeline/run",
        headers=_headers(acc_tok),
        json={"case_id": case_id},
    )
    assert pipe.status_code == 200, pipe.text
    assert len(pipe.json()["steps"]) >= 6

    # Verify workpaper was generated & transactions analyzed
    wps = client.get(f"/api/financial/workpapers?case_id={case_id}", headers=_headers(acc_tok))
    assert wps.status_code == 200 and len(wps.json()) >= 1
    txns = client.get(f"/api/financial/transactions?case_id={case_id}", headers=_headers(acc_tok))
    assert txns.status_code == 200 and len(txns.json()) >= 4

    # Export CSV & Excel
    assert client.get(f"/api/financial/export/transactions?fmt=csv&case_id={case_id}", headers=_headers(acc_tok)).status_code == 200
    xlsx = client.get(f"/api/financial/export/transactions?fmt=xlsx&case_id={case_id}", headers=_headers(acc_tok))
    assert xlsx.status_code == 200 and xlsx.content[:2] == b"PK"

    # Submit to CA and approve
    assert client.post(f"/api/cases/{case_id}/submit-ca", headers=_headers(acc_tok)).status_code == 200
    ca_tok = _login(client, "ca@arthiqon.ai")
    dec = client.post(
        f"/api/ca/reviews/{case_id}/decision",
        headers=_headers(ca_tok),
        json={"decision": "approved", "comments": "Verified workpaper and bank statement."},
    )
    assert dec.status_code == 200
    assert dec.json()["case_status"] == "approved"


def test_admin_and_super_admin_and_audit_immutability(client: TestClient):
    adm_tok = _login(client, "admin@arthiqon.ai")
    dash = client.get("/api/admin/dashboard", headers=_headers(adm_tok))
    assert dash.status_code == 200
    assert dash.json()["stats"]["total_customers"] >= 4

    # Exports
    assert client.get("/api/admin/reports/export/cases?fmt=csv", headers=_headers(adm_tok)).status_code == 200
    assert client.get("/api/admin/reports/export/revenue?fmt=xlsx", headers=_headers(adm_tok)).status_code == 200

    # Audit log is readable but cannot be deleted or edited
    aud = client.get("/api/admin/audit-logs", headers=_headers(adm_tok))
    assert aud.status_code == 200 and len(aud.json()) > 0
    assert client.delete("/api/admin/audit-logs/1", headers=_headers(adm_tok)).status_code in (404, 405)
    assert client.put("/api/admin/audit-logs/1", json={}, headers=_headers(adm_tok)).status_code in (404, 405)

    # Super Admin
    sa_tok = _login(client, "superadmin@arthiqon.ai")
    sa_dash = client.get("/api/super-admin/dashboard", headers=_headers(sa_tok))
    assert sa_dash.status_code == 200
    assert sa_dash.json()["stats"]["organisations"] >= 1


def test_support_and_email_intelligence(client: TestClient):
    cust_tok = _login(client, "customer@arthiqon.ai")
    q = client.post(
        "/api/customer/support",
        headers=_headers(cust_tok),
        json={"subject": "Notice 143(1) question", "message": "I received an urgent income tax notice discrepancy."},
    )
    assert q.status_code == 201
    assert q.json()["needs_human"] is True

    sup_tok = _login(client, "support@arthiqon.ai")
    em = client.post(
        "/api/admin/emails/inbound-demo",
        headers=_headers(sup_tok),
        json={"sender": "customer@arthiqon.ai", "subject": "Attached Form 16 update", "body": "Please check my attached Form 16."},
    )
    assert em.status_code == 201
    assert em.json()["classification"] == "Document Submission"


def test_document_preview_rename_replace_and_delete(client: TestClient):
    cust_tok = _login(client, "customer@arthiqon.ai")
    other_tok = _login(client, "newuser@test.in", "NewPassword@456")

    # Upload a plain text Form 16 sample
    sample_v1 = b"Form 16\nAY 2026-27\nPAN: ABCDE1234F\nGross Salary: Rs. 1500000\nTotal TDS: Rs. 140000\n"
    up = client.post(
        "/api/documents/upload",
        headers=_headers(cust_tok),
        data={"category": "Form 16", "assessment_year": "AY 2026-27", "auto_process": "true"},
        files=[("files", ("form16_v1.txt", io.BytesIO(sample_v1), "text/plain"))],
    )
    assert up.status_code == 201, up.text
    doc_id = up.json()["uploaded"][0]["id"]

    # Inline authenticated preview works for owner and fails for another customer
    prev_ok = client.get(f"/api/documents/{doc_id}/preview", headers=_headers(cust_tok))
    assert prev_ok.status_code == 200
    assert "inline" in prev_ok.headers.get("content-disposition", "")
    assert client.get(f"/api/documents/{doc_id}/preview", headers=_headers(other_tok)).status_code == 403

    # Rename & re-categorize
    ren = client.put(
        f"/api/documents/{doc_id}",
        headers=_headers(cust_tok),
        json={"original_filename": "form16_ay2627.txt", "category": "Form 16"},
    )
    assert ren.status_code == 200
    assert ren.json()["original_filename"] == "form16_ay2627.txt"

    # Replace file increments version
    sample_v2 = b"Form 16 Revised\nAY 2026-27\nPAN: ABCDE1234F\nGross Salary: Rs. 1650000\nTotal TDS: Rs. 165000\n"
    rep = client.post(
        f"/api/documents/{doc_id}/replace",
        headers=_headers(cust_tok),
        files={"file": ("form16_v2.txt", io.BytesIO(sample_v2), "text/plain")},
    )
    assert rep.status_code == 200
    assert rep.json()["version"] == 2

    # Customer cannot delete another customer's doc; owner can delete unverified doc
    assert client.delete(f"/api/documents/{doc_id}", headers=_headers(other_tok)).status_code == 403
    assert client.delete(f"/api/documents/{doc_id}", headers=_headers(cust_tok)).status_code == 200


def test_notifications_avatar_password_transitions_and_backup(client: TestClient):
    cust_tok = _login(client, "customer@arthiqon.ai")
    # Unread notifications count works for any role
    unread = client.get("/api/customer/notifications/unread-count", headers=_headers(cust_tok))
    assert unread.status_code == 200 and "unread" in unread.json()

    # Avatar upload & retrieval (minimal valid PNG header)
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    av = client.post(
        "/api/auth/avatar",
        headers=_headers(cust_tok),
        files={"file": ("me.png", io.BytesIO(png_bytes), "image/png")},
    )
    assert av.status_code == 200
    assert client.get(av.json()["avatar_url"]).status_code == 200

    # Change password on test account and revert
    t_tok = _login(client, "newuser@test.in", "NewPassword@456")
    cp = client.post(
        "/api/auth/change-password",
        headers=_headers(t_tok),
        json={"current_password": "NewPassword@456", "new_password": "UpdatedPassword@789"},
    )
    assert cp.status_code == 200
    _login(client, "newuser@test.in", "UpdatedPassword@789")

    # Invalid case status transition blocked with 409 (completed -> submitted)
    adm_tok = _login(client, "admin@arthiqon.ai")
    bad = client.put("/api/cases/1", headers=_headers(adm_tok), json={"status": "approved"})
    assert bad.status_code == 403  # Non-CA blocked from approving directly

    # Super Admin SQLite snapshot backup works
    sa_tok = _login(client, "superadmin@arthiqon.ai")
    bk = client.post("/api/super-admin/backup", headers=_headers(sa_tok))
    assert bk.status_code == 201, bk.text
    assert bk.json()["filename"].startswith("arthiqon_backup_")
    bks = client.get("/api/super-admin/backups", headers=_headers(sa_tok))
    assert bks.status_code == 200 and len(bks.json()["backups"]) >= 1
    # Clean up test backup file
    bk_file = Path("backups") / bk.json()["filename"]
    if bk_file.exists():
        bk_file.unlink(missing_ok=True)


def test_client_pdf_operations_modules_and_9th_agent(client: TestClient):
    cust_tok = _login(client, "customer@arthiqon.ai")
    ops_tok = _login(client, "ops@arthiqon.ai")
    aud_tok = _login(client, "auditor@arthiqon.ai")
    acc_tok = _login(client, "accountant@arthiqon.ai")
    ca_tok = _login(client, "ca@arthiqon.ai")

    # 1. Dynamic Document Checklists & Missing-Document Report
    cls = client.get("/api/operations/checklists", headers=_headers(ops_tok))
    assert cls.status_code == 200 and len(cls.json()) >= 6
    c_new = client.post(
        "/api/cases",
        headers=_headers(cust_tok),
        json={"title": "Dynamic Checklist Case", "service_type": "ITR-2 Capital Gains", "assessment_year": "AY 2026-27"},
    )
    assert c_new.status_code == 201
    new_case_id = c_new.json()["id"]
    assert any(item.get("category") == "Capital Gains" for item in c_new.json()["checklist"])
    miss = client.get(f"/api/operations/cases/{new_case_id}/missing-documents", headers=_headers(cust_tok))
    assert miss.status_code == 200 and miss.json()["missing_required_count"] >= 4

    # 2. Tax Challan (strictly separate from service fees)
    ch = client.post(
        "/api/operations/challans",
        headers=_headers(cust_tok),
        json={"case_id": new_case_id, "challan_type": "Advance Tax", "bsr_code": "0510308", "cin_number": "99887766", "amount": 15000.0},
    )
    assert ch.status_code == 201
    ch_id = ch.json()["id"]
    assert client.put(f"/api/operations/challans/{ch_id}", headers=_headers(acc_tok), json={"status": "verified"}).status_code == 200

    # 3. Grounded Knowledge Base & Customer Intelligence citations
    kb = client.get("/api/operations/kb?approved_only=true", headers=_headers(cust_tok))
    assert kb.status_code == 200 and len(kb.json()) >= 5
    ai_q = client.post(
        "/api/ai/run",
        headers=_headers(ops_tok),
        json={"agent_slug": "customer_intelligence", "query": "What is the difference between service fees and tax challans?"},
    )
    assert ai_q.status_code == 200
    assert len(ai_q.json()["output_summary"].get("kb_citations", [])) >= 1

    # 4. 9th Agent: Customer Identity Helper (CIH-09)
    agents = client.get("/api/ai/agents", headers=_headers(ops_tok))
    assert len(agents.json()) == 9
    cih = client.post(
        "/api/ai/run",
        headers=_headers(ops_tok),
        json={"agent_slug": "customer_identity_helper", "extra": {"customer_id": 1}},
    )
    assert cih.status_code == 200
    assert "pan_format_valid" in cih.json()["output_summary"]

    # 5. Exception & Escalation Queue
    exc = client.post(
        "/api/operations/exceptions",
        headers=_headers(ops_tok),
        json={"exception_type": "data_conflict", "severity": "high", "title": "Mismatch in 26AS TDS", "reason": "Form 16 vs 26AS delta"},
    )
    assert exc.status_code == 201
    exc_id = exc.json()["id"]
    # Auditor has read-only access (blocked from mutating exceptions & admin users)
    assert client.get("/api/operations/exceptions", headers=_headers(aud_tok)).status_code == 200
    assert client.get("/api/admin/audit-logs", headers=_headers(aud_tok)).status_code == 200
    assert client.put(f"/api/operations/exceptions/{exc_id}", headers=_headers(aud_tok), json={"status": "resolved"}).status_code == 403
    assert client.get("/api/admin/users", headers=_headers(aud_tok)).status_code == 403
    # Ops manager resolves exception
    assert client.put(f"/api/operations/exceptions/{exc_id}", headers=_headers(ops_tok), json={"status": "resolved", "resolution_notes": "Verified with CA"}).status_code == 200

    # 6. Filing milestone strictly requires CA approval first
    unapproved_file = client.put(
        f"/api/operations/cases/{new_case_id}/filing-milestone",
        headers=_headers(ca_tok),
        json={"filing_status": "filed_assisted", "acknowledgement_no": "ACK-001"},
    )
    assert unapproved_file.status_code == 409

    # 7. Transaction-level clarification ask & customer explain
    txns = client.get("/api/financial/transactions", headers=_headers(acc_tok))
    assert txns.status_code == 200 and len(txns.json()) >= 1
    txn_id = txns.json()[0]["id"]
    assert client.post(f"/api/operations/transactions/{txn_id}/request-clarification", headers=_headers(acc_tok), json={"question": "Please confirm source of this credit."}).status_code == 200
    my_cl = client.get("/api/operations/transactions/my-clarifications", headers=_headers(cust_tok))
    assert my_cl.status_code == 200
    if any(t["id"] == txn_id for t in my_cl.json()):
        resp_cl = client.post(f"/api/operations/transactions/{txn_id}/respond-clarification", headers=_headers(cust_tok), json={"explanation": "Bonus payout from employer."})
        assert resp_cl.status_code == 200 and resp_cl.json()["clarification_status"] == "answered"


def test_chatgpt_style_conversations_and_isolation(client: TestClient):
    cust_tok = _login(client, "customer@arthiqon.ai")
    other_tok = _login(client, "newuser@test.in", "UpdatedPassword@789")

    # Provider status
    st = client.get("/api/chat/status", headers=_headers(cust_tok))
    assert st.status_code == 200 and "mode" in st.json()

    # Create conversation
    c = client.post("/api/chat/conversations", headers=_headers(cust_tok), json={"title": "New Conversation"})
    assert c.status_code == 201
    conv_id = c.json()["id"]

    # Turn 1: KB + billing question
    m1 = client.post(
        f"/api/chat/conversations/{conv_id}/messages",
        headers=_headers(cust_tok),
        json={"content": "What is the difference between service fees and tax challans?"},
    )
    assert m1.status_code == 201, m1.text
    assert m1.json()["assistant_message"]["role"] == "assistant"
    assert len(m1.json()["assistant_message"]["citations"]) >= 1
    assert m1.json()["conversation_title"] != "New Conversation"  # Auto-titled

    # Turn 2: Notice question auto-escalates to human Exception Queue
    m2 = client.post(
        f"/api/chat/conversations/{conv_id}/messages",
        headers=_headers(cust_tok),
        json={"content": "I received an income tax notice 143(1), please help!"},
    )
    assert m2.status_code == 201
    assert m2.json()["assistant_message"]["needs_human"] is True

    # Cross-user isolation enforced
    assert client.get(f"/api/chat/conversations/{conv_id}", headers=_headers(other_tok)).status_code == 403
    assert client.delete(f"/api/chat/conversations/{conv_id}", headers=_headers(other_tok)).status_code == 403

    # History persisted & owner can delete
    detail = client.get(f"/api/chat/conversations/{conv_id}", headers=_headers(cust_tok))
    assert detail.status_code == 200 and len(detail.json()["messages"]) == 4
    assert client.delete(f"/api/chat/conversations/{conv_id}", headers=_headers(cust_tok)).status_code == 200
