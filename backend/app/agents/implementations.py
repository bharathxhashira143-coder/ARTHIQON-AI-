from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.agents.llm_client import llm_client
from app.models.entities import (
    AgentExecution,
    AIAgentConfig,
    CaseTimeline,
    Customer,
    Document,
    EmailMessage,
    Employee,
    ExceptionTask,
    ExtractedData,
    FinancialTransaction,
    KnowledgeBaseArticle,
    Notification,
    TaxCase,
    User,
    Workpaper,
)
from app.services.doc_processor import (
    categorize_transaction,
    extract_structured_fields,
    extract_text_and_pages,
    parse_transactions_from_rows,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Agent Registry Metadata (8 Specialised Agents)
# ---------------------------------------------------------------------------
DEFAULT_AGENT_SPECS: List[Dict[str, Any]] = [
    {
        "slug": "customer_intelligence",
        "name": "Customer Intelligence Agent",
        "short_code": "CIA-01",
        "description": "Understands customer requests, identifies intent, extracts entities, answers supported questions, and routes complex issues to human professionals.",
        "instructions": "Classify customer intent accurately, answer only supported general workflow queries, never give final statutory tax advice, and escalate sensitive/notice/refund disputes to human executives.",
        "tools": ["intent_classifier", "entity_extractor", "kb_responder", "case_router"],
        "permissions": ["read_customer_profile", "read_case_summary", "create_support_draft"],
    },
    {
        "slug": "email_intelligence",
        "name": "Email Intelligence Agent",
        "short_code": "EIA-02",
        "description": "Classifies incoming emails (enquiry, doc submission, complaint, follow-up), matches customers/cases, drafts replies, and suggests case creation.",
        "instructions": "Match sender email against customer records, label message category, recommend case creation when new filing request is detected, and draft polite formal replies without claiming final transmission.",
        "tools": ["email_classifier", "customer_matcher", "case_matcher", "reply_drafter"],
        "permissions": ["read_emails", "read_customer_directory", "draft_email"],
    },
    {
        "slug": "document_intelligence",
        "name": "Document Intelligence Agent",
        "short_code": "DIA-03",
        "description": "Reads PDF, Excel, CSV, text and image documents; classifies document type, extracts values with page references, flags missing fields & duplicates, and scores confidence.",
        "instructions": "Extract only grounded values present in the document. Record exact page numbers and text snippets. Flag duplicates via SHA-256 checksum and report OCR limitations transparently.",
        "tools": ["pdf_parser", "spreadsheet_parser", "duplicate_detector", "field_extractor", "ocr_hook"],
        "permissions": ["read_documents", "write_extracted_data", "flag_duplicates"],
    },
    {
        "slug": "financial_analysis",
        "name": "Financial Analysis Agent",
        "short_code": "FAA-04",
        "description": "Parses bank statements, normalizes transactions, flags salary/interest/rent/dividend/refund/transfer indicators, detects anomalies & duplicates, and prepares financial summaries.",
        "instructions": "Treat all AI transaction classifications as suggestions requiring professional accountant verification. Flag unusual high-value credits, unmatched items, and duplicate postings.",
        "tools": ["bank_statement_parser", "txn_categorizer", "anomaly_detector", "duplicate_finder", "summary_builder"],
        "permissions": ["read_documents", "write_financial_transactions", "generate_financial_summary"],
    },
    {
        "slug": "historical_comparison",
        "name": "Historical Comparison Agent",
        "short_code": "HCA-05",
        "description": "Compares available assessment years for a customer, highlighting income-source deltas, investment variations, and notable inconsistencies without labeling them tax errors.",
        "instructions": "Compare FY/AY financial records objectively. Note percentage changes and newly added or dropped income heads. Never accuse or automatically label differences as tax errors.",
        "tools": ["ay_comparator", "delta_calculator", "inconsistency_highlighter"],
        "permissions": ["read_workpapers", "read_financial_transactions", "generate_comparison_report"],
    },
    {
        "slug": "case_management",
        "name": "Case Management Agent",
        "short_code": "CMA-06",
        "description": "Organises case details, recommends priority, suggests balanced accountant assignments, monitors deadlines, detects overdue items, and recommends escalations.",
        "instructions": "Inspect case urgency, pending docs, deadline proximity, and employee workload capacity. Recommend actions for admin/accountant approval without overriding human ownership.",
        "tools": ["priority_scorer", "workload_balancer", "deadline_monitor", "escalation_advisor"],
        "permissions": ["read_cases", "read_employee_workload", "update_ai_summary"],
    },
    {
        "slug": "tax_workpaper",
        "name": "Tax Workpaper Assistant",
        "short_code": "TWA-07",
        "description": "Organises extracted data and analyzed transactions into structured draft tax workpapers, computes preliminary Old vs New regime estimates, and lists missing disclosures.",
        "instructions": "Always attach professional disclaimer. Never file or approve returns independently. Clearly flag missing documents or unverified AI classifications before CA submission.",
        "tools": ["income_aggregator", "regime_calculator", "missing_info_auditor", "workpaper_builder"],
        "permissions": ["read_extracted_data", "read_transactions", "write_draft_workpaper"],
    },
    {
        "slug": "notification",
        "name": "Notification Agent",
        "short_code": "NFA-08",
        "description": "Generates structured reminders for missing documents, task assignments, pending CA approvals, and customer status updates while recording delivery status honestly.",
        "instructions": "Draft concise, courteous notifications tailored to recipient role. Mark delivery mode honestly (in-app delivered vs email simulated/queued when external SMTP/API is unconfigured).",
        "tools": ["template_renderer", "missing_doc_reminder", "approval_alerter", "delivery_tracker"],
        "permissions": ["read_cases", "write_notifications"],
    },
    {
        "slug": "customer_identity_helper",
        "name": "Customer Identity Helper",
        "short_code": "CIH-09",
        "description": "Validates PAN format, detects duplicate customer records, verifies OTP/session status, and routes ambiguous matches to staff without treating PAN as a password.",
        "instructions": "PAN is a matching identifier only, never an authentication secret. Require OTP/session verification before linking accounts; send ambiguous matches to human queue.",
        "tools": ["pan_validator", "duplicate_customer_detector", "otp_status_checker"],
        "permissions": ["read_customer_directory", "flag_identity_exceptions"],
    },
]


def _estimate_indian_tax_new_regime(taxable: float) -> float:
    """Illustrative FY 2025-26 / AY 2026-27 New Regime slab estimate (with 4% cess)."""
    income = max(0.0, taxable - 75000.0)  # Standard deduction
    if income <= 1200000:
        return 0.0  # Section 87A rebate threshold illustration
    slabs = [
        (400000, 0.0),
        (400000, 0.05),
        (400000, 0.10),
        (400000, 0.15),
        (400000, 0.20),
        (400000, 0.25),
        (float("inf"), 0.30),
    ]
    tax = 0.0
    rem = income
    for width, rate in slabs:
        chunk = min(rem, width)
        tax += chunk * rate
        rem -= chunk
        if rem <= 0:
            break
    return round(tax * 1.04, 2)


def _estimate_indian_tax_old_regime(gross: float, deductions: float) -> float:
    """Illustrative Old Regime slab estimate (with standard deduction 50k + 4% cess)."""
    income = max(0.0, gross - 50000.0 - deductions)
    if income <= 500000:
        return 0.0
    tax = 0.0
    if income > 250000:
        tax += min(income - 250000, 250000) * 0.05
    if income > 500000:
        tax += min(income - 500000, 500000) * 0.20
    if income > 1000000:
        tax += (income - 1000000) * 0.30
    return round(tax * 1.04, 2)


def run_agent_logic(
    db: Session,
    agent_cfg: AIAgentConfig,
    *,
    case_id: Optional[int] = None,
    document_id: Optional[int] = None,
    query: Optional[str] = None,
    email_id: Optional[int] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Executes the real workflow logic for a specific agent.
    Returns dict with: output_summary, engine_mode, requires_human_review, input_summary.
    """
    slug = agent_cfg.slug
    extra = extra or {}
    engine_mode = "deterministic"
    requires_human_review = False

    # ------------------------------------------------------------------
    # 1. Customer Intelligence Agent
    # ------------------------------------------------------------------
    if slug == "customer_intelligence":
        text = (query or "").strip()
        if not text and case_id:
            tc = db.query(TaxCase).filter(TaxCase.id == case_id).first()
            text = f"Status check for case {tc.case_number}: {tc.title}" if tc else "General customer query"
        low = text.lower()
        intent = "general_enquiry"
        needs_human = False
        reply = ""

        if any(k in low for k in ["notice", "penalty", "scrutiny", "143(", "148", "complaint", "dispute", "urgent", "wrong"]):
            intent = "escalation_or_notice"
            needs_human = True
            reply = (
                "This query relates to a tax notice, discrepancy, or urgent issue that requires "
                "review by a qualified human professional. We have flagged it for our Support & CA team."
            )
        elif any(k in low for k in ["upload", "form 16", "26as", "ais", "bank statement", "document"]):
            intent = "document_submission_help"
            reply = (
                "You can securely upload Form 16, AIS, Form 26AS, Bank Statements, Rent Receipts, "
                "and Investment Proofs from the Upload Documents screen (PDF, Excel, CSV, or images up to 15 MB). "
                "Our Document Intelligence Agent will automatically extract key fields for accountant review."
            )
        elif any(k in low for k in ["status", "track", "progress", "pending", "deadline", "when"]):
            intent = "case_status_enquiry"
            if case_id:
                tc = db.query(TaxCase).filter(TaxCase.id == case_id).first()
                if tc:
                    reply = (
                        f"Case {tc.case_number} ({tc.service_type}, {tc.assessment_year}) is currently "
                        f"'{tc.status.replace('_', ' ').title()}' at {tc.progress_percent}% progress."
                    )
            if not reply:
                reply = "You can view live progress, timeline updates, and clarification requests inside My Cases."
        elif any(k in low for k in ["payment", "invoice", "fee", "receipt", "challan"]):
            intent = "billing_or_payment"
            reply = (
                "Professional service fees and invoices are tracked separately from government tax challans "
                "in your Payments section. Note that ARTHIQON AI never requests your e-filing portal password or OTP."
            )
        elif any(k in low for k in ["regime", "old vs new", "80c", "deduction", "tax save"]):
            intent = "tax_regime_guidance"
            needs_human = True
            reply = (
                "Our Tax Workpaper Assistant can generate an illustrative Old vs New regime comparison once your "
                "Form 16 and deduction proofs are uploaded. Final regime selection is confirmed by your assigned CA."
            )
        else:
            reply = (
                "Thank you for contacting ARTHIQON AI Support. Your request has been logged and classified. "
                "For case-specific statutory guidance, our accountant or CA will respond inside your case thread."
            )

        # Grounded retrieval from firm-approved KnowledgeBaseArticle records
        kb_hits = []
        tokens = [w for w in re.findall(r"[a-z0-9]{3,}", low) if w not in {"the", "and", "for", "with", "that", "this", "from", "have", "what", "how", "can"}]
        for art in db.query(KnowledgeBaseArticle).filter(KnowledgeBaseArticle.is_approved == True).all():  # noqa: E712
            hay = f"{art.title} {art.content} {' '.join(art.tags or [])}".lower()
            score = sum(1 for tok in tokens if tok in hay)
            if score > 0:
                kb_hits.append((score, art))
        kb_hits.sort(key=lambda x: x[0], reverse=True)
        citations = [{"id": a.id, "title": a.title, "category": a.category} for _, a in kb_hits[:2]]
        kb_context = "\n".join(f"- [{a.title}]: {a.content}" for _, a in kb_hits[:2])
        if kb_hits and intent == "general_enquiry":
            top_art = kb_hits[0][1]
            reply = f"{top_art.content} (Source: {top_art.title})"

        # Optionally enhance phrasing via live Ollama/OpenAI if connected
        llm_res = llm_client.generate(
            prompt=f"Customer message: {text}\nDetected intent: {intent}\nApproved KB facts:\n{kb_context or 'None matched'}\nDraft a concise, grounded 2-sentence reply for an Indian CA firm portal. Cite KB facts only and never give final statutory tax advice.",
            system_prompt=agent_cfg.instructions,
            provider=agent_cfg.provider,
            model=agent_cfg.model_name,
            timeout=agent_cfg.timeout_seconds,
        )
        if llm_res["used_llm"] and llm_res["text"]:
            reply = llm_res["text"]
            engine_mode = llm_res["engine_mode"]

        return {
            "input_summary": {"query": text[:200], "case_id": case_id},
            "output_summary": {
                "detected_intent": intent,
                "needs_human": needs_human,
                "recommended_route": "support_escalation" if needs_human else "self_service_kb",
                "kb_citations": citations,
                "response": reply,
            },
            "engine_mode": engine_mode,
            "requires_human_review": needs_human,
        }

    # ------------------------------------------------------------------
    # 2. Email Intelligence Agent
    # ------------------------------------------------------------------
    if slug == "email_intelligence":
        email_obj = db.query(EmailMessage).filter(EmailMessage.id == email_id).first() if email_id else None
        subject = email_obj.subject if email_obj else extra.get("subject", "General enquiry")
        body = email_obj.body if email_obj else (query or extra.get("body", ""))
        sender = email_obj.sender if email_obj else extra.get("sender", "unknown@example.com")
        combined = f"{subject} {body}".lower()

        if any(k in combined for k in ["attached", "form 16", "statement", "document", "ais", "26as"]):
            classification = "Document Submission"
            suggest_case = True
        elif any(k in combined for k in ["complaint", "delay", "unhappy", "wrong", "escalat", "refund issue"]):
            classification = "Complaint"
            suggest_case = False
            requires_human_review = True
        elif any(k in combined for k in ["follow up", "update", "status", "reminder", "pending"]):
            classification = "Follow-up"
            suggest_case = False
        elif any(k in combined for k in ["invoice", "payment", "fee", "receipt", "bill"]):
            classification = "Billing"
            suggest_case = False
        else:
            classification = "Enquiry"
            suggest_case = "itr" in combined or "filing" in combined or "tax" in combined

        matched_user = db.query(User).filter(User.email.ilike(sender)).first()
        matched_customer = (
            db.query(Customer).filter(Customer.user_id == matched_user.id).first()
            if matched_user
            else None
        )
        matched_case = None
        if matched_customer:
            matched_case = (
                db.query(TaxCase)
                .filter(TaxCase.customer_id == matched_customer.id)
                .order_by(TaxCase.created_at.desc())
                .first()
            )

        draft = (
            f"Dear {matched_user.full_name if matched_user else 'Valued Client'},\n\n"
            f"Thank you for your email regarding \"{subject}\". Our team has classified this as "
            f"{classification}"
            + (f" linked to Case {matched_case.case_number}." if matched_case else ".")
            + " An executive will review and update you shortly.\n\nWarm regards,\nARTHIQON AI Operations Desk"
        )

        if email_obj:
            email_obj.classification = classification
            email_obj.matched_customer_id = matched_customer.id if matched_customer else None
            email_obj.matched_case_id = matched_case.id if matched_case else None
            email_obj.suggested_draft = draft
            email_obj.suggested_create_case = suggest_case
            db.flush()

        return {
            "input_summary": {"email_id": email_id, "sender": sender, "subject": subject},
            "output_summary": {
                "classification": classification,
                "matched_customer_id": matched_customer.id if matched_customer else None,
                "matched_case_id": matched_case.id if matched_case else None,
                "suggested_create_case": suggest_case,
                "suggested_draft": draft,
            },
            "engine_mode": engine_mode,
            "requires_human_review": requires_human_review,
        }

    # ------------------------------------------------------------------
    # 3. Document Intelligence Agent
    # ------------------------------------------------------------------
    if slug == "document_intelligence":
        doc = None
        if document_id:
            doc = db.query(Document).filter(Document.id == document_id).first()
        elif case_id:
            doc = (
                db.query(Document)
                .filter(Document.case_id == case_id)
                .order_by(Document.created_at.desc())
                .first()
            )
        if not doc:
            return {
                "input_summary": {"case_id": case_id, "document_id": document_id},
                "output_summary": {"message": "No document found to analyze. Upload a document first."},
                "engine_mode": engine_mode,
                "requires_human_review": False,
            }

        file_path = Path(doc.storage_path)
        if file_path.exists():
            pages, meta = extract_text_and_pages(file_path, doc.original_filename)
            parsed = extract_structured_fields(pages, doc.original_filename, doc.category)
        else:
            # Handle seeded demo document gracefully
            existing_ext = (
                db.query(ExtractedData)
                .filter(ExtractedData.document_id == doc.id)
                .order_by(ExtractedData.created_at.desc())
                .first()
            )
            if existing_ext:
                return {
                    "input_summary": {"document_id": doc.id, "filename": doc.original_filename},
                    "output_summary": {
                        "detected_doc_type": existing_ext.detected_doc_type,
                        "fields": existing_ext.fields,
                        "missing_fields": existing_ext.missing_fields,
                        "confidence": existing_ext.confidence,
                        "summary": existing_ext.summary,
                        "note": "Reused existing extraction snapshot for demo record.",
                    },
                    "engine_mode": existing_ext.engine_mode,
                    "requires_human_review": bool(existing_ext.missing_fields),
                }
            meta = {"ocr_status": "demo_record"}
            parsed = {
                "detected_doc_type": doc.category,
                "fields": {"filename": doc.original_filename, "assessment_year": doc.assessment_year},
                "missing_fields": ["verification_pending"],
                "source_references": [{"field": "filename", "page": 1, "snippet": doc.original_filename}],
                "confidence": 0.65,
                "summary": f"Demo document metadata indexed for {doc.original_filename}.",
                "page_count": doc.page_count or 1,
            }

        # Duplicate detection by SHA-256
        dup_doc = None
        if doc.sha256_hash:
            dup_doc = (
                db.query(Document)
                .filter(
                    Document.sha256_hash == doc.sha256_hash,
                    Document.id != doc.id,
                    Document.customer_id == doc.customer_id,
                )
                .first()
            )
        if dup_doc:
            doc.is_duplicate = True
            doc.duplicate_of_id = dup_doc.id

        doc.page_count = parsed["page_count"]
        doc.processing_status = "completed"
        doc.status = "processed"
        if doc.category == "Other" and parsed["detected_doc_type"] != "Other":
            doc.category = parsed["detected_doc_type"]

        ext_rec = ExtractedData(
            document_id=doc.id,
            case_id=doc.case_id,
            detected_doc_type=parsed["detected_doc_type"],
            summary=parsed["summary"],
            fields=parsed["fields"],
            missing_fields=parsed["missing_fields"],
            source_references=parsed["source_references"],
            confidence=parsed["confidence"],
            engine_mode=engine_mode,
        )
        db.add(ext_rec)
        db.flush()

        requires_human_review = bool(parsed["missing_fields"] or doc.is_duplicate or parsed["confidence"] < 0.7)
        return {
            "input_summary": {"document_id": doc.id, "filename": doc.original_filename},
            "output_summary": {
                "extraction_id": ext_rec.id,
                "detected_doc_type": parsed["detected_doc_type"],
                "fields_extracted": len(parsed["fields"]),
                "missing_fields": parsed["missing_fields"],
                "confidence": parsed["confidence"],
                "is_duplicate": doc.is_duplicate,
                "ocr_status": meta.get("ocr_status", "ok"),
                "summary": parsed["summary"],
            },
            "engine_mode": engine_mode,
            "requires_human_review": requires_human_review,
        }

    # ------------------------------------------------------------------
    # 4. Financial Analysis Agent
    # ------------------------------------------------------------------
    if slug == "financial_analysis":
        imported_count = 0
        if document_id:
            doc = db.query(Document).filter(Document.id == document_id).first()
            if doc and Path(doc.storage_path).exists():
                _, meta = extract_text_and_pages(Path(doc.storage_path), doc.original_filename)
                rows = meta.get("table_rows") or []
                if rows:
                    parsed_txns = parse_transactions_from_rows(rows)
                    existing_sigs = {
                        (t.txn_date, round(t.amount, 2), t.description[:40])
                        for t in db.query(FinancialTransaction)
                        .filter(FinancialTransaction.customer_id == doc.customer_id)
                        .all()
                    }
                    for pt in parsed_txns:
                        sig = (pt["txn_date"], round(pt["amount"], 2), pt["description"][:40])
                        is_dup = sig in existing_sigs
                        existing_sigs.add(sig)
                        db.add(
                            FinancialTransaction(
                                customer_id=doc.customer_id,
                                case_id=doc.case_id or case_id,
                                document_id=doc.id,
                                assessment_year=doc.assessment_year,
                                is_duplicate=is_dup,
                                is_unmatched=pt["category"] == "Unclassified",
                                **pt,
                            )
                        )
                        imported_count += 1
                    db.flush()

        q = db.query(FinancialTransaction)
        if case_id:
            q = q.filter(FinancialTransaction.case_id == case_id)
        txns = q.all()

        totals: Dict[str, float] = {}
        unusual = 0
        duplicates = 0
        unmatched = 0
        for t in txns:
            totals[t.category] = round(totals.get(t.category, 0.0) + t.amount, 2)
            if t.is_unusual:
                unusual += 1
            if t.is_duplicate:
                duplicates += 1
            if t.is_unmatched or t.category == "Unclassified":
                unmatched += 1

        requires_human_review = unusual > 0 or duplicates > 0 or unmatched > 0
        return {
            "input_summary": {"case_id": case_id, "document_id": document_id, "transactions_analyzed": len(txns)},
            "output_summary": {
                "imported_from_document": imported_count,
                "transactions_analyzed": len(txns),
                "category_totals": totals,
                "unusual_flagged": unusual,
                "duplicates_flagged": duplicates,
                "unmatched_flagged": unmatched,
                "note": "AI classifications are suggestions requiring professional accountant verification.",
            },
            "engine_mode": engine_mode,
            "requires_human_review": requires_human_review,
        }

    # ------------------------------------------------------------------
    # 5. Historical Comparison Agent
    # ------------------------------------------------------------------
    if slug == "historical_comparison":
        customer_id = extra.get("customer_id")
        if case_id and not customer_id:
            tc = db.query(TaxCase).filter(TaxCase.id == case_id).first()
            if tc:
                customer_id = tc.customer_id
        q = db.query(Workpaper)
        if customer_id:
            q = q.filter(Workpaper.customer_id == customer_id)
        wps = q.order_by(Workpaper.assessment_year.asc()).all()
        by_ay: Dict[str, Dict[str, float]] = {}
        for wp in wps:
            by_ay[wp.assessment_year] = {
                "total_income": round(wp.total_income, 2),
                "gross_salary": round(wp.gross_salary, 2),
                "interest_income": round(wp.interest_income, 2),
                "capital_gains": round(wp.capital_gains, 2),
                "deductions_80c_80d": round(wp.deductions_80c_80d, 2),
                "tds_claimed": round(wp.tds_claimed, 2),
            }
        ays = sorted(by_ay.keys())
        deltas: List[Dict[str, Any]] = []
        inconsistencies: List[str] = []
        if len(ays) >= 2:
            prev_ay, curr_ay = ays[-2], ays[-1]
            for metric in ["total_income", "gross_salary", "interest_income", "deductions_80c_80d"]:
                p_val = by_ay[prev_ay][metric]
                c_val = by_ay[curr_ay][metric]
                diff = round(c_val - p_val, 2)
                pct = round((diff / p_val) * 100, 1) if p_val > 0 else None
                deltas.append({"metric": metric, "previous_ay": prev_ay, "previous": p_val, "current_ay": curr_ay, "current": c_val, "delta": diff, "pct_change": pct})
                if pct is not None and abs(pct) >= 25:
                    inconsistencies.append(
                        f"{metric.replace('_', ' ').title()} changed by {pct}% between {prev_ay} and {curr_ay} (note for professional review — not automatically an error)."
                    )

        return {
            "input_summary": {"customer_id": customer_id, "assessment_years": ays},
            "output_summary": {
                "years_compared": ays,
                "yearly_snapshots": by_ay,
                "deltas": deltas,
                "observations": inconsistencies or ["No major variance (>25%) flagged across available years."],
            },
            "engine_mode": engine_mode,
            "requires_human_review": bool(inconsistencies),
        }

    # ------------------------------------------------------------------
    # 6. Case Management Agent
    # ------------------------------------------------------------------
    if slug == "case_management":
        tc = db.query(TaxCase).filter(TaxCase.id == case_id).first() if case_id else None
        if not tc:
            overdue = db.query(TaxCase).filter(TaxCase.due_date < utcnow(), TaxCase.status.notin_(["approved", "completed"])).count()
            total = db.query(TaxCase).count()
            return {
                "input_summary": {"scope": "portfolio"},
                "output_summary": {"total_cases": total, "overdue_cases": overdue, "recommendation": "Review overdue cases for escalation." if overdue else "All active cases on schedule."},
                "engine_mode": engine_mode,
                "requires_human_review": overdue > 0,
            }

        employees = db.query(Employee).filter(Employee.status == "active").all()
        best_emp = None
        best_load = 999
        for emp in employees:
            u = db.query(User).filter(User.id == emp.user_id).first()
            if u and u.role == "accountant":
                active_cnt = db.query(TaxCase).filter(TaxCase.assigned_accountant_id == emp.id, TaxCase.status.notin_(["approved", "completed"])).count()
                if active_cnt < best_load:
                    best_load = active_cnt
                    best_emp = {"employee_id": emp.id, "name": u.full_name, "active_cases": active_cnt}

        days_left = (tc.due_date - utcnow()).days if tc.due_date else 14
        suggested_priority = "urgent" if days_left <= 2 else "high" if days_left <= 5 else "medium" if days_left <= 12 else "low"
        doc_count = db.query(Document).filter(Document.case_id == tc.id).count()
        escalation = days_left < 0 or (days_left <= 3 and tc.progress_percent < 60)

        summary = (
            f"Case {tc.case_number} ({tc.service_type}, {tc.assessment_year}): {doc_count} document(s) attached, "
            f"status '{tc.status}', progress {tc.progress_percent}%. Recommended priority: {suggested_priority.upper()}."
            + (f" Suggested accountant: {best_emp['name']} ({best_emp['active_cases']} active cases)." if best_emp else "")
            + (" ESCALATION RECOMMENDED due to approaching/missed deadline." if escalation else "")
        )
        tc.ai_summary = summary
        db.flush()

        return {
            "input_summary": {"case_id": tc.id, "case_number": tc.case_number},
            "output_summary": {
                "suggested_priority": suggested_priority,
                "suggested_accountant": best_emp,
                "documents_attached": doc_count,
                "days_to_deadline": days_left,
                "escalation_recommended": escalation,
                "case_summary": summary,
            },
            "engine_mode": engine_mode,
            "requires_human_review": escalation,
        }

    # ------------------------------------------------------------------
    # 7. Tax Workpaper Assistant
    # ------------------------------------------------------------------
    if slug == "tax_workpaper":
        tc = db.query(TaxCase).filter(TaxCase.id == case_id).first() if case_id else None
        if not tc:
            return {
                "input_summary": {"case_id": case_id},
                "output_summary": {"message": "Specify a case_id to build a draft tax workpaper."},
                "engine_mode": engine_mode,
                "requires_human_review": False,
            }

        txns = db.query(FinancialTransaction).filter(FinancialTransaction.case_id == tc.id).all()
        exts = db.query(ExtractedData).filter(ExtractedData.case_id == tc.id).all()

        salary = sum(t.amount for t in txns if t.category == "Salary" and t.txn_type == "credit")
        interest = sum(t.amount for t in txns if t.category == "Interest" and t.txn_type == "credit")
        rent = sum(t.amount for t in txns if t.category == "Rent" and t.txn_type == "credit")
        dividend = sum(t.amount for t in txns if t.category == "Dividend" and t.txn_type == "credit")
        investments = sum(t.amount for t in txns if t.category == "Investment")
        tds_est = 0.0

        for e in exts:
            f = e.fields or {}
            for key, target in [("gross_salary", "salary"), ("tds_deducted", "tds"), ("interest_income", "interest")]:
                raw = f.get(key)
                if raw:
                    try:
                        val = float(re.sub(r"[^0-9.]", "", str(raw)))
                        if target == "salary" and val > salary:
                            salary = val
                        elif target == "tds" and val > tds_est:
                            tds_est = val
                        elif target == "interest" and val > interest:
                            interest = val
                    except ValueError:
                        pass

        total_inc = round(salary + interest + rent + dividend, 2)
        ded_cap = round(min(225000.0, investments), 2)
        tax_new = _estimate_indian_tax_new_regime(total_inc)
        tax_old = _estimate_indian_tax_old_regime(total_inc, ded_cap)
        recommended = "new" if tax_new <= tax_old else "old"

        missing: List[str] = []
        cats = {d.category for d in db.query(Document).filter(Document.case_id == tc.id).all()}
        if "Form 16" not in cats and salary > 0:
            missing.append("Form 16 (Salary TDS verification)")
        if "AIS" not in cats:
            missing.append("AIS (Annual Information Statement)")
        if "Form 26AS" not in cats:
            missing.append("Form 26AS (Tax credit verification)")

        wp_summary = (
            f"Draft workpaper for {tc.case_number} ({tc.assessment_year}). "
            f"Total computed income: INR {total_inc:,.2f}. Illustrative New Regime tax: INR {tax_new:,.2f} vs "
            f"Old Regime tax: INR {tax_old:,.2f} (Recommended: {recommended.upper()} Regime)."
        )

        wp = db.query(Workpaper).filter(Workpaper.case_id == tc.id).order_by(Workpaper.version.desc()).first()
        next_ver = (wp.version + 1) if wp else 1
        new_wp = Workpaper(
            case_id=tc.id,
            customer_id=tc.customer_id,
            assessment_year=tc.assessment_year,
            title=f"Draft Computation — {tc.case_number} (v{next_ver})",
            version=next_ver,
            status="draft",
            gross_salary=round(salary, 2),
            interest_income=round(interest, 2),
            rental_income=round(rent, 2),
            other_income=round(dividend, 2),
            total_income=total_inc,
            deductions_80c_80d=ded_cap,
            tds_claimed=round(tds_est, 2),
            estimated_tax_old=tax_old,
            estimated_tax_new=tax_new,
            recommended_regime=recommended,
            missing_items=missing,
            summary=wp_summary,
            data_snapshot={"transactions_count": len(txns), "extractions_count": len(exts)},
            prepared_by_name="Tax Workpaper Assistant (AI)",
            ai_generated=True,
        )
        db.add(new_wp)
        db.flush()

        return {
            "input_summary": {"case_id": tc.id, "transactions_used": len(txns), "extractions_used": len(exts)},
            "output_summary": {
                "workpaper_id": new_wp.id,
                "version": next_ver,
                "total_income": total_inc,
                "estimated_tax_new": tax_new,
                "estimated_tax_old": tax_old,
                "recommended_regime": recommended,
                "missing_items": missing,
                "summary": wp_summary,
            },
            "engine_mode": engine_mode,
            "requires_human_review": True,
        }

    # ------------------------------------------------------------------
    # 8. Notification Agent
    # ------------------------------------------------------------------
    if slug == "notification":
        tc = db.query(TaxCase).filter(TaxCase.id == case_id).first() if case_id else None
        created = 0
        if tc:
            cust = db.query(Customer).filter(Customer.id == tc.customer_id).first()
            if cust:
                notif = Notification(
                    user_id=cust.user_id,
                    case_id=tc.id,
                    channel="in_app",
                    title=f"Case Update — {tc.case_number}",
                    message=f"Automated AI processing update for {tc.title} ({tc.assessment_year}). Status: {tc.status.replace('_', ' ').title()}. Please review your portal for any pending documents.",
                    category="reminder",
                    delivery_status="delivered",
                )
                db.add(notif)
                created += 1
            if tc.assigned_accountant_id:
                emp = db.query(Employee).filter(Employee.id == tc.assigned_accountant_id).first()
                if emp:
                    db.add(
                        Notification(
                            user_id=emp.user_id,
                            case_id=tc.id,
                            channel="in_app",
                            title=f"AI Review Ready — {tc.case_number}",
                            message=f"Draft analysis updated for {tc.title}. Please verify extractions and workpapers before submitting for CA approval.",
                            category="assignment",
                            delivery_status="delivered",
                        )
                    )
                    created += 1
            db.flush()

        return {
            "input_summary": {"case_id": case_id},
            "output_summary": {
                "notifications_created": created,
                "channels": {"in_app": "delivered", "email": "simulated_demo_mode"},
                "message": f"Created {created} in-app notification(s). External email/SMS providers are in demo mode.",
            },
            "engine_mode": engine_mode,
            "requires_human_review": False,
        }

    # ------------------------------------------------------------------
    # 9. Customer Identity Helper (PAN validation & duplicate check)
    # ------------------------------------------------------------------
    if slug == "customer_identity_helper":
        pan_re = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
        cust_id = extra.get("customer_id")
        pan = str(extra.get("pan_number", "")).strip().upper()
        cust = db.query(Customer).filter(Customer.id == cust_id).first() if cust_id else None
        if cust and not pan:
            pan = (cust.pan_number or "").strip().upper()
        pan_valid = bool(pan and pan_re.match(pan))
        duplicates = []
        if pan:
            q = db.query(Customer).filter(Customer.pan_number == pan)
            if cust:
                q = q.filter(Customer.id != cust.id)
            duplicates = [c.customer_code for c in q.all()]
        verified_user = False
        if cust:
            u = db.query(User).filter(User.id == cust.user_id).first()
            verified_user = bool(u and u.email_verified)
        ambiguous = bool(duplicates) or (bool(pan) and not pan_valid) or not verified_user
        if ambiguous and cust:
            db.add(
                ExceptionTask(
                    exception_type="unmatched_customer",
                    severity="high" if duplicates else "medium",
                    status="open",
                    title=f"Identity review required for {cust.customer_code}",
                    reason=(
                        f"PAN valid: {pan_valid}, duplicates found: {duplicates}, email/OTP verified: {verified_user}."
                    ),
                    source_entity="customer",
                    source_id=str(cust.id),
                    customer_id=cust.id,
                )
            )
            db.flush()
        return {
            "input_summary": {"customer_id": cust_id, "pan_masked": f"{pan[:2]}*****{pan[-3:]}" if len(pan) >= 5 else ""},
            "output_summary": {
                "pan_format_valid": pan_valid,
                "duplicate_customer_codes": duplicates,
                "otp_or_email_verified": verified_user,
                "requires_manual_match": ambiguous,
                "note": "PAN is used strictly as a matching identifier, never as an authentication secret.",
            },
            "engine_mode": engine_mode,
            "requires_human_review": ambiguous,
        }

    return {
        "input_summary": {},
        "output_summary": {"error": f"Unknown agent slug: {slug}"},
        "engine_mode": engine_mode,
        "requires_human_review": False,
    }
