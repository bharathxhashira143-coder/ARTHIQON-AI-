from __future__ import annotations

import io
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.agents.orchestrator import execute_single_agent
from app.core.database import get_db
from app.core.security import log_audit, require_roles
from app.models.entities import Customer, FinancialTransaction, TaxCase, User, Workpaper
from app.schemas.common import TransactionCorrectionRequest
from app.services.export_service import build_csv_bytes, build_excel_bytes

router = APIRouter(prefix="/api/financial", tags=["Financial Analysis"])


@router.get("/transactions")
def list_transactions(
    case_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    category: str = "",
    flagged_only: bool = False,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(FinancialTransaction)
    if case_id:
        q = q.filter(FinancialTransaction.case_id == case_id)
    if customer_id:
        q = q.filter(FinancialTransaction.customer_id == customer_id)
    if category:
        q = q.filter(FinancialTransaction.category == category)
    if flagged_only:
        q = q.filter(
            (FinancialTransaction.is_unusual == True)  # noqa: E712
            | (FinancialTransaction.is_duplicate == True)  # noqa: E712
            | (FinancialTransaction.is_unmatched == True)  # noqa: E712
        )
    rows = q.order_by(FinancialTransaction.txn_date.desc()).limit(500).all()
    return [
        {
            "id": t.id,
            "customer_id": t.customer_id,
            "case_id": t.case_id,
            "document_id": t.document_id,
            "assessment_year": t.assessment_year,
            "txn_date": t.txn_date,
            "description": t.description,
            "reference_no": t.reference_no,
            "amount": t.amount,
            "txn_type": t.txn_type,
            "category": t.category,
            "ai_suggested_category": t.ai_suggested_category,
            "confidence": t.confidence,
            "source_page": t.source_page,
            "is_unusual": t.is_unusual,
            "is_duplicate": t.is_duplicate,
            "is_unmatched": t.is_unmatched,
            "is_verified": t.is_verified,
            "notes": t.notes,
        }
        for t in rows
    ]


@router.put("/transactions/{txn_id}")
def correct_transaction(
    txn_id: int,
    payload: TransactionCorrectionRequest,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    t = db.query(FinancialTransaction).filter(FinancialTransaction.id == txn_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    old_cat = t.category
    t.category = payload.category
    t.notes = payload.notes or ""
    t.is_verified = payload.is_verified
    t.is_unmatched = payload.category == "Unclassified"
    log_audit(
        db,
        action="transaction_category_corrected",
        entity_type="financial_transaction",
        entity_id=str(t.id),
        user=current_user,
        case_id=t.case_id,
        details={"from": old_cat, "to": payload.category, "amount": t.amount},
    )
    db.commit()
    return {"id": t.id, "category": t.category, "is_verified": t.is_verified}


@router.get("/summary")
def financial_summary(
    case_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(FinancialTransaction)
    if case_id:
        q = q.filter(FinancialTransaction.case_id == case_id)
    if customer_id:
        q = q.filter(FinancialTransaction.customer_id == customer_id)
    txns = q.all()

    by_category: dict[str, float] = {}
    total_credit = 0.0
    total_debit = 0.0
    for t in txns:
        by_category[t.category] = round(by_category.get(t.category, 0.0) + t.amount, 2)
        if t.txn_type == "credit":
            total_credit += t.amount
        else:
            total_debit += t.amount

    return {
        "total_transactions": len(txns),
        "total_credits": round(total_credit, 2),
        "total_debits": round(total_debit, 2),
        "income_summary": {
            "salary": by_category.get("Salary", 0.0),
            "interest": by_category.get("Interest", 0.0),
            "rent": by_category.get("Rent", 0.0),
            "dividend": by_category.get("Dividend", 0.0),
            "refund": by_category.get("Refund", 0.0),
        },
        "expense_summary": {
            "expenses": by_category.get("Expense", 0.0),
            "investments": by_category.get("Investment", 0.0),
            "tax_payments": by_category.get("Tax Payment", 0.0),
            "transfers": by_category.get("Transfer", 0.0),
        },
        "flags": {
            "unusual": sum(1 for t in txns if t.is_unusual),
            "duplicates": sum(1 for t in txns if t.is_duplicate),
            "unmatched": sum(1 for t in txns if t.is_unmatched or t.category == "Unclassified"),
        },
        "by_category": [{"category": k, "amount": v} for k, v in sorted(by_category.items(), key=lambda x: x[1], reverse=True)],
    }


@router.get("/historical-comparison/{customer_id}")
def historical_comparison(
    customer_id: int,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    rec = execute_single_agent(
        db,
        "historical_comparison",
        extra={"customer_id": customer_id},
        triggered_by_name=current_user.full_name,
        triggered_by_role=current_user.role,
    )
    return rec.output_summary


@router.get("/workpapers")
def list_workpapers(
    case_id: Optional[int] = None,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(Workpaper)
    if case_id:
        q = q.filter(Workpaper.case_id == case_id)
    rows = q.order_by(Workpaper.updated_at.desc()).all()
    out = []
    for w in rows:
        tc = db.query(TaxCase).filter(TaxCase.id == w.case_id).first()
        cust = db.query(Customer).filter(Customer.id == w.customer_id).first()
        u = db.query(User).filter(User.id == cust.user_id).first() if cust else None
        out.append(
            {
                "id": w.id,
                "case_id": w.case_id,
                "case_number": tc.case_number if tc else "",
                "customer_name": u.full_name if u else "",
                "assessment_year": w.assessment_year,
                "title": w.title,
                "version": w.version,
                "status": w.status,
                "gross_salary": w.gross_salary,
                "interest_income": w.interest_income,
                "rental_income": w.rental_income,
                "other_income": w.other_income,
                "total_income": w.total_income,
                "deductions_80c_80d": w.deductions_80c_80d,
                "tds_claimed": w.tds_claimed,
                "estimated_tax_old": w.estimated_tax_old,
                "estimated_tax_new": w.estimated_tax_new,
                "recommended_regime": w.recommended_regime,
                "missing_items": w.missing_items,
                "summary": w.summary,
                "prepared_by_name": w.prepared_by_name,
                "ai_generated": w.ai_generated,
                "disclaimer": w.disclaimer,
                "created_at": w.created_at.isoformat(),
            }
        )
    return out


@router.post("/workpapers/generate/{case_id}")
def generate_workpaper(
    case_id: int,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    rec = execute_single_agent(
        db,
        "tax_workpaper",
        case_id=case_id,
        triggered_by_name=current_user.full_name,
        triggered_by_role=current_user.role,
    )
    return {"execution_status": rec.status, "result": rec.output_summary}


@router.get("/export/transactions")
def export_transactions(
    fmt: str = "csv",
    case_id: Optional[int] = None,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(FinancialTransaction)
    if case_id:
        q = q.filter(FinancialTransaction.case_id == case_id)
    txns = q.order_by(FinancialTransaction.txn_date.asc()).all()
    headers = ["txn_date", "assessment_year", "description", "reference_no", "txn_type", "amount", "category", "confidence", "is_unusual", "is_duplicate", "is_unmatched", "is_verified"]
    rows = [{h: getattr(t, h) for h in headers} for t in txns]
    if fmt.lower() == "xlsx":
        content = build_excel_bytes("Transactions", headers, rows)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="arthiqon_transactions.xlsx"'},
        )
    content = build_csv_bytes(headers, rows)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="arthiqon_transactions.csv"'},
    )
