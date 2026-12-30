from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_text_and_pages(file_path: Path, filename: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Extract text page-by-page from PDF, CSV, Excel, JSON, TXT, or Image metadata."""
    ext = Path(filename).suffix.lower()
    pages: List[Dict[str, Any]] = []
    meta: Dict[str, Any] = {"extension": ext, "ocr_status": "not_needed", "table_rows": []}

    try:
        if ext == ".pdf":
            extracted_with_fitz = False
            try:
                import fitz  # PyMuPDF if installed

                doc = fitz.open(str(file_path))
                for idx, page in enumerate(doc, start=1):
                    pages.append({"page": idx, "text": page.get_text("text") or ""})
                doc.close()
                meta["pdf_engine"] = "pymupdf"
                extracted_with_fitz = True
            except ImportError:
                pass
            except Exception:
                pass

            if not extracted_with_fitz:
                try:
                    from pypdf import PdfReader

                    reader = PdfReader(str(file_path))
                    for idx, page in enumerate(reader.pages, start=1):
                        text = page.extract_text() or ""
                        pages.append({"page": idx, "text": text})
                    meta["pdf_engine"] = "pypdf"
                except Exception as exc:
                    meta["ocr_status"] = f"pdf_parse_error: {exc}"
                    pages.append({"page": 1, "text": ""})

            if not any(p["text"].strip() for p in pages) and meta["ocr_status"] == "not_needed":
                meta["ocr_status"] = "tesseract_not_configured"

        elif ext in (".csv", ".txt", ".json"):
            raw = file_path.read_text(encoding="utf-8", errors="replace")
            pages.append({"page": 1, "text": raw[:20000]})
            if ext == ".csv":
                reader = csv.DictReader(io.StringIO(raw))
                rows = [dict(r) for r in reader]
                meta["table_rows"] = rows[:500]
                meta["columns"] = reader.fieldnames or []

        elif ext in (".xlsx", ".xls"):
            try:
                import openpyxl

                wb = openpyxl.load_workbook(str(file_path), data_only=True, read_only=True)
                for p_idx, sheet_name in enumerate(wb.sheetnames, start=1):
                    ws = wb[sheet_name]
                    lines: List[str] = []
                    headers: List[str] = []
                    rows: List[Dict[str, Any]] = []
                    for r_idx, row in enumerate(ws.iter_rows(values_only=True)):
                        vals = [str(v) if v is not None else "" for v in row]
                        if not any(vals):
                            continue
                        lines.append(f"Row {r_idx + 1}: " + " | ".join(vals))
                        if r_idx == 0:
                            headers = [v.strip() or f"col_{i}" for i, v in enumerate(vals)]
                        elif headers and len(rows) < 500:
                            rows.append(
                                {headers[i]: vals[i] if i < len(vals) else "" for i in range(len(headers))}
                            )
                    pages.append({"page": p_idx, "text": f"[Sheet: {sheet_name}]\n" + "\n".join(lines[:400])})
                    if p_idx == 1 and rows:
                        meta["table_rows"] = rows
                        meta["columns"] = headers
                wb.close()
            except Exception as exc:
                pages.append({"page": 1, "text": f"Spreadsheet read error: {exc}"})

        elif ext in (".png", ".jpg", ".jpeg", ".webp"):
            size_kb = round(file_path.stat().st_size / 1024, 1)
            dims = ""
            try:
                from PIL import Image  # Pillow if installed

                with Image.open(file_path) as img:
                    dims = f", {img.width}x{img.height}px, mode={img.mode}"
                    meta["image_dimensions"] = {"width": img.width, "height": img.height, "format": img.format}
            except ImportError:
                pass
            except Exception:
                pass
            meta["ocr_status"] = "tesseract_not_configured"
            pages.append(
                {
                    "page": 1,
                    "text": f"Image document uploaded: {filename} ({size_kb} KB{dims}). "
                    "Tesseract OCR is not installed in this environment; configure Tesseract for pixel-level OCR.",
                }
            )
        elif ext in (".docx", ".doc"):
            size_kb = round(file_path.stat().st_size / 1024, 1)
            extracted_doc = ""
            if ext == ".docx":
                try:
                    import zipfile
                    import xml.etree.ElementTree as ET

                    with zipfile.ZipFile(file_path, "r") as zf:
                        if "word/document.xml" in zf.namelist():
                            tree = ET.fromstring(zf.read("word/document.xml"))
                            extracted_doc = " ".join(t.text for t in tree.iter() if t.text and t.tag.endswith("}t"))
                except Exception:
                    extracted_doc = ""
            if extracted_doc.strip():
                pages.append({"page": 1, "text": extracted_doc[:20000]})
            else:
                meta["ocr_status"] = "word_binary_preview_only"
                pages.append({"page": 1, "text": f"Word document uploaded: {filename} ({size_kb} KB). Manual review recommended."})
        else:
            raw = file_path.read_text(encoding="utf-8", errors="replace")
            pages.append({"page": 1, "text": raw[:10000]})
    except Exception as exc:
        pages.append({"page": 1, "text": f"Extraction error: {exc}"})
        meta["ocr_status"] = "error"

    if not pages:
        pages.append({"page": 1, "text": ""})
    return pages, meta


def classify_document_type(filename: str, text: str, declared_category: str = "") -> str:
    combined = f"{filename} {declared_category} {text[:2500]}".lower()
    patterns = [
        ("Form 16", ["form 16", "form16", "part a", "part b", "tds on salary", "deductor"]),
        ("Form 26AS", ["26as", "annual tax statement", "traces"]),
        ("AIS", ["annual information statement", "ais", "sft-", "tis"]),
        ("Bank Statement", ["bank statement", "opening balance", "closing balance", "neft", "imps", "upi", "withdrawal", "deposit"]),
        ("Rent Receipt", ["rent receipt", "landlord", "hra", "monthly rent"]),
        ("Investment Proof", ["80c", "ppf", "elss", "lic", "nps", "80d", "health insurance", "mediclaim"]),
        ("Donation Receipt", ["80g", "donation", "charitable trust"]),
        ("Capital Gains", ["capital gain", "stcg", "ltcg", "zerodha", "groww", "cams", "kfintech", "mutual fund"]),
        ("Tax Challan", ["challan 280", "bsr code", "self assessment tax", "advance tax", "cin"]),
    ]
    for doc_type, keywords in patterns:
        if any(kw in combined for kw in keywords):
            return doc_type
    return declared_category or "Other"


def extract_structured_fields(
    pages: List[Dict[str, Any]], filename: str, declared_category: str = ""
) -> Dict[str, Any]:
    full_text = "\n".join(p.get("text", "") for p in pages)
    doc_type = classify_document_type(filename, full_text, declared_category)

    fields: Dict[str, Any] = {}
    refs: List[Dict[str, Any]] = []

    def add_field(name: str, value: Any, page: int, snippet: str):
        if name not in fields and value:
            fields[name] = value
            refs.append({"field": name, "page": page, "snippet": snippet[:160]})

    pan_re = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b")
    tan_re = re.compile(r"\b([A-Z]{4}[0-9]{5}[A-Z])\b")
    ay_re = re.compile(r"\b(AY\s*20\d{2}-\d{2}|20\d{2}-\d{2})\b", re.IGNORECASE)
    date_re = re.compile(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b")
    money_re = re.compile(r"(?:INR|Rs\.?|₹)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", re.IGNORECASE)

    for p in pages:
        pno = p["page"]
        txt = p.get("text", "")
        if not txt:
            continue

        if m := pan_re.search(txt):
            val = m.group(1)
            add_field("pan_masked", f"{val[:2]}*****{val[-3:]}", pno, m.group(0))
        if m := tan_re.search(txt):
            add_field("deductor_tan", m.group(1), pno, m.group(0))
        if m := ay_re.search(txt):
            add_field("assessment_year", m.group(1).upper(), pno, m.group(0))

        # Contextual numeric labels
        for label, key in [
            (r"gross\s+salary[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "gross_salary"),
            (r"total\s+(?:tax\s+deducted|tds)[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "tds_deducted"),
            (r"interest\s+(?:income|earned|credited)[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "interest_income"),
            (r"total\s+deductions?[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "total_deductions"),
            (r"opening\s+balance[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "opening_balance"),
            (r"closing\s+balance[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "closing_balance"),
            (r"rent\s+(?:amount|paid)[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "rent_amount"),
            (r"challan\s+(?:amount|paid)[:\s₹Rs.]*([0-9,]+(?:\.[0-9]{1,2})?)", "challan_amount"),
            (r"bsr\s+code[:\s]*([0-9]{7})", "bsr_code"),
        ]:
            if m := re.search(label, txt, re.IGNORECASE):
                add_field(key, m.group(1), pno, m.group(0))

        if "dates_detected" not in fields:
            dates = date_re.findall(txt)[:5]
            if dates:
                add_field("dates_detected", dates, pno, ", ".join(dates))

        if "amounts_sample" not in fields:
            amounts = money_re.findall(txt)[:6]
            if amounts:
                add_field("amounts_sample", amounts, pno, ", ".join(amounts))

    # Expected fields per doc type to flag missing items
    expected_map = {
        "Form 16": ["pan_masked", "deductor_tan", "assessment_year", "gross_salary", "tds_deducted"],
        "Form 26AS": ["pan_masked", "assessment_year", "tds_deducted"],
        "AIS": ["pan_masked", "assessment_year"],
        "Bank Statement": ["opening_balance", "closing_balance", "dates_detected"],
        "Rent Receipt": ["rent_amount", "dates_detected"],
        "Tax Challan": ["bsr_code", "challan_amount", "assessment_year"],
    }
    expected = expected_map.get(doc_type, ["assessment_year", "dates_detected"])
    missing = [f for f in expected if f not in fields]

    found_ratio = (len(expected) - len(missing)) / max(len(expected), 1)
    confidence = round(min(0.96, max(0.35, 0.45 + 0.5 * found_ratio)), 2)
    if not full_text.strip():
        confidence = 0.25

    summary = (
        f"Classified as {doc_type} ({len(pages)} page(s)). "
        f"Extracted {len(fields)} structured field(s) with {int(confidence * 100)}% confidence. "
        + (f"Missing expected fields: {', '.join(missing)}." if missing else "All key expected fields detected.")
    )

    return {
        "detected_doc_type": doc_type,
        "fields": fields,
        "missing_fields": missing,
        "source_references": refs,
        "confidence": confidence,
        "summary": summary,
        "page_count": len(pages),
    }


def categorize_transaction(description: str, txn_type: str, amount: float) -> Tuple[str, float, bool]:
    desc = (description or "").lower()
    if any(k in desc for k in ["salary", "payroll", "sal cr", "employer", "stipend"]):
        return "Salary", 0.94, False
    if any(k in desc for k in ["int pd", "interest", "sb int", "fd int", "savings int"]):
        return "Interest", 0.91, False
    if any(k in desc for k in ["dividend", "div ", "eq div"]):
        return "Dividend", 0.90, False
    if any(k in desc for k in ["rent", "landlord", "lease", "hra"]):
        return "Rent", 0.87, False
    if any(k in desc for k in ["refund", "reversal", "it refund", "cpc"]):
        return "Refund", 0.88, False
    if any(k in desc for k in ["advance tax", "self assessment", "income tax", "challan", "cbd", "nsdl tax"]):
        return "Tax Payment", 0.93, False
    if any(k in desc for k in ["ppf", "elss", "mutual fund", "sip", "lic", "nps", "zerodha", "groww", "cams", "fd booked"]):
        return "Investment", 0.86, False
    if any(k in desc for k in ["self transfer", "own account", "neft own", "internal transfer", "sweep"]):
        return "Transfer", 0.82, False
    is_unusual = amount >= 250000 and txn_type == "credit"
    if txn_type == "debit":
        return "Expense", 0.68, amount >= 200000
    return "Unclassified", 0.52, is_unusual


def parse_transactions_from_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert CSV/Excel table rows into normalized transaction records."""
    parsed: List[Dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        norm = {str(k).strip().lower(): str(v).strip() for k, v in row.items() if k is not None}
        date_val = norm.get("date") or norm.get("txn_date") or norm.get("transaction date") or norm.get("value date") or ""
        desc_val = norm.get("description") or norm.get("narration") or norm.get("particulars") or norm.get("remarks") or ""
        ref_val = norm.get("reference") or norm.get("ref") or norm.get("utr") or norm.get("ref_no") or ""

        def to_float(raw: str) -> float:
            cleaned = re.sub(r"[^0-9.-]", "", raw or "")
            try:
                return float(cleaned) if cleaned else 0.0
            except ValueError:
                return 0.0

        credit = to_float(norm.get("credit") or norm.get("deposit") or norm.get("cr") or "")
        debit = to_float(norm.get("debit") or norm.get("withdrawal") or norm.get("dr") or "")
        amt_single = to_float(norm.get("amount") or "")
        type_hint = (norm.get("type") or norm.get("txn_type") or "").lower()

        if credit > 0:
            amount, txn_type = credit, "credit"
        elif debit > 0:
            amount, txn_type = debit, "debit"
        elif amt_single != 0:
            txn_type = "credit" if ("cr" in type_hint or amt_single > 0) and "dr" not in type_hint else "debit"
            amount = abs(amt_single)
        else:
            continue

        if not desc_val and not date_val:
            continue
        cat, conf, unusual = categorize_transaction(desc_val, txn_type, amount)
        parsed.append(
            {
                "txn_date": date_val or f"2026-01-{(idx % 28) + 1:02d}",
                "description": desc_val or "Bank Entry",
                "reference_no": ref_val,
                "amount": round(amount, 2),
                "txn_type": txn_type,
                "category": cat,
                "ai_suggested_category": cat,
                "confidence": conf,
                "is_unusual": unusual,
                "source_page": 1,
            }
        )
    return parsed
