from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.llm_client import llm_client
from app.core.database import get_db
from app.core.security import get_current_user, log_audit
from app.models.entities import (
    ChatConversation,
    ChatMessage,
    ChecklistTemplate,
    Customer,
    Document,
    ExceptionTask,
    Invoice,
    KnowledgeBaseArticle,
    TaxCase,
    TaxChallan,
    User,
)

router = APIRouter(prefix="/api/chat", tags=["AI Assistant Chatbot"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New Conversation", max_length=200)
    case_id: Optional[int] = None


class ChatSendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)


def _serialize_message(m: ChatMessage) -> Dict[str, Any]:
    return {
        "id": m.id,
        "role": m.role,
        "content": m.content,
        "engine_mode": m.engine_mode,
        "model_name": m.model_name,
        "citations": m.citations or [],
        "needs_human": bool(m.needs_human),
        "created_at": m.created_at.isoformat(),
    }


def _serialize_conversation(c: ChatConversation, include_messages: bool = False) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "id": c.id,
        "title": c.title,
        "case_id": c.case_id,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
        "message_count": len(c.messages),
    }
    if include_messages:
        data["messages"] = [_serialize_message(m) for m in c.messages]
    return data


def _build_grounded_context(
    db: Session, user: User, user_text: str, case_id: Optional[int]
) -> Dict[str, Any]:
    low = user_text.lower()
    citations: List[Dict[str, str]] = []
    facts: List[str] = []
    needs_human = False

    # 1. Detect escalation triggers (tax notices, disputes, urgent complaints)
    if any(k in low for k in ["notice", "143(", "139(9)", "148", "penalty", "scrutiny", "dispute", "complaint", "legal"]):
        needs_human = True

    # 2. Match firm-approved Knowledge Base articles
    stop = {"the", "and", "for", "with", "that", "this", "from", "have", "what", "how", "can", "are", "you", "your", "please", "about", "tell", "give"}
    tokens = [w for w in re.findall(r"[a-z0-9]{3,}", low) if w not in stop]
    kb_hits = []
    for art in db.query(KnowledgeBaseArticle).filter(KnowledgeBaseArticle.is_approved == True).all():  # noqa: E712
        hay = f"{art.title} {art.content} {' '.join(art.tags or [])}".lower()
        score = sum(1 for tok in tokens if tok in hay)
        if score > 0:
            kb_hits.append((score, art))
    kb_hits.sort(key=lambda x: x[0], reverse=True)
    for _, art in kb_hits[:3]:
        citations.append({"type": "kb", "label": art.title, "detail": art.category})
        facts.append(f"[KB — {art.title}]: {art.content}")

    # 3. Live user-scoped cases & financial summary
    cust = db.query(Customer).filter(Customer.user_id == user.id).first() if user.role == "customer" else None
    case_q = db.query(TaxCase)
    if cust:
        case_q = case_q.filter(TaxCase.customer_id == cust.id)
    if case_id:
        case_q = case_q.filter(TaxCase.id == case_id)
    cases = case_q.order_by(TaxCase.updated_at.desc()).limit(5).all()

    if cases:
        case_lines = []
        for c in cases:
            case_lines.append(
                f"{c.case_number} ({c.service_type}, {c.assessment_year}): status='{c.status}', progress={c.progress_percent}%, filing='{c.filing_status or 'not_filed'}', refund='{c.refund_status or 'not_applicable'}'"
            )
            if c.id == case_id or any(w in low for w in ["case", "status", "track", "progress", "refund", "filing", "my "]):
                citations.append({"type": "case", "label": c.case_number, "detail": c.status.replace("_", " ")})
        facts.append("Live cases visible to user:\n- " + "\n- ".join(case_lines))

    # 4. Pending invoices vs tax challans (strictly separated)
    if cust and any(w in low for w in ["pay", "payment", "invoice", "fee", "challan", "due", "bill"]):
        invs = db.query(Invoice).filter(Invoice.customer_id == cust.id).all()
        pending_amt = sum(i.total_amount for i in invs if i.status in ("pending", "overdue"))
        challans = db.query(TaxChallan).filter(TaxChallan.customer_id == cust.id).all()
        facts.append(f"Customer pending professional service fees: INR {pending_amt:,.2f}. Recorded government tax challans: {len(challans)}.")

    # 5. Document counts & checklist info
    if any(w in low for w in ["doc", "document", "upload", "form 16", "26as", "ais", "checklist", "missing", "itr"]):
        doc_q = db.query(Document)
        if cust:
            doc_q = doc_q.filter(Document.customer_id == cust.id)
        facts.append(f"Documents accessible in vault: {doc_q.count()}.")
        for svc_key in ["ITR-1 Filing", "ITR-2 Capital Gains", "ITR-3 Business", "ITR-4 Presumptive"]:
            if svc_key.split()[0].lower() in low:
                tpl = db.query(ChecklistTemplate).filter(ChecklistTemplate.service_type == svc_key, ChecklistTemplate.is_active == True).first()  # noqa: E712
                if tpl:
                    req = [i.get("label", "") for i in (tpl.items or []) if i.get("required")]
                    facts.append(f"Required checklist for {svc_key}: {', '.join(req)}.")
                    citations.append({"type": "checklist", "label": f"{svc_key} Checklist", "detail": f"v{tpl.version}"})

    # Deduplicate citations
    seen = set()
    unique_citations = []
    for ci in citations:
        key = (ci["type"], ci["label"])
        if key not in seen:
            seen.add(key)
            unique_citations.append(ci)

    return {
        "citations": unique_citations[:5],
        "kb_hits": [a for _, a in kb_hits[:3]],
        "cases": cases,
        "facts": facts,
        "needs_human": needs_human,
        "cust": cust,
    }


def _build_grounded_fallback_reply(user: User, user_text: str, ctx: Dict[str, Any]) -> str:
    low = user_text.lower()
    parts: List[str] = []

    if ctx["needs_human"]:
        parts.append(
            "**Human CA Review Required:** Your message appears to involve a tax notice, discrepancy, penalty, or dispute. "
            "I cannot provide final legal or statutory tax advice automatically — I have flagged this for our human Support & Chartered Accountant team."
        )

    if any(w in low for w in ["hi", "hello", "hey", "good morning", "good evening"]) and len(low.split()) <= 4:
        return (
            f"Hello **{user.full_name}**! I'm the **ARTHIQON AI Assistant**.\n\n"
            "I can help you with:\n"
            "- Live **tax case status**, progress, and filing/refund milestones\n"
            "- **Document checklists** (Form 16, AIS, Form 26AS, Bank Statements, Capital Gains)\n"
            "- Separating **professional service fees** from **government tax challans**\n"
            "- Answering questions from the **firm-approved Knowledge Base**\n"
            "- Escalating **tax notices or disputes** directly to a human CA\n\n"
            "*Note: Local Ollama LLM is currently offline, so I'm responding in **Grounded Database Mode** using verified live records.*"
        )

    if ctx["kb_hits"]:
        top = ctx["kb_hits"][0]
        parts.append(f"**{top.title}**\n{top.content}")

    if any(w in low for w in ["case", "status", "track", "progress", "refund", "filing", "my "]) and ctx["cases"]:
        lines = [
            f"- **{c.case_number}** ({c.service_type}, {c.assessment_year}) — `{c.status.replace('_', ' ')}` · **{c.progress_percent}%** complete · Filing: `{c.filing_status or 'not_filed'}` · Refund: `{c.refund_status or 'not_applicable'}`"
            for c in ctx["cases"][:4]
        ]
        parts.append("**Live Case Status:**\n" + "\n".join(lines))

    if any(w in low for w in ["checklist", "required", "itr-1", "itr-2", "itr-3", "itr-4"]) and any("Required checklist" in f for f in ctx["facts"]):
        for f in ctx["facts"]:
            if f.startswith("Required checklist"):
                parts.append(f"**{f.split(':', 1)[0]}:** {f.split(':', 1)[1].strip()}")

    if any(w in low for w in ["pay", "payment", "invoice", "fee", "challan", "bill"]) and any("pending professional" in f for f in ctx["facts"]):
        for f in ctx["facts"]:
            if "pending professional" in f:
                parts.append(f"**Billing Snapshot:** {f}")

    if not parts:
        parts.append(
            "I checked your live **ARTHIQON AI** records and approved Knowledge Base, and I don't want to invent an unverified answer.\n\n"
            "Try asking about:\n"
            "- *\"What is my active case status?\"*\n"
            "- *\"What documents do I need for ITR-1?\"*\n"
            "- *\"Difference between service fees and tax challans\"*\n"
            "- *\"How does CA approval work?\"*\n\n"
            "*(Tip: Run `ollama serve` with `llama3.2` or configure `OPENAI_API_KEY` for full open-ended ChatGPT-style conversation.)*"
        )

    parts.append("_Mode: Grounded DB Fallback (live Ollama/OpenAI not connected — zero fabricated claims)._")
    return "\n\n".join(parts)


@router.get("/status")
def chat_status(current_user: User = Depends(get_current_user)):  # noqa: ARG001
    return llm_client.check_status()


@router.get("/conversations")
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatConversation)
        .filter(ChatConversation.user_id == current_user.id)
        .order_by(ChatConversation.updated_at.desc())
        .all()
    )
    return [_serialize_conversation(c) for c in rows]


@router.post("/conversations", status_code=201)
def create_conversation(
    payload: ConversationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.case_id and current_user.role == "customer":
        cust = db.query(Customer).filter(Customer.user_id == current_user.id).first()
        tc = db.query(TaxCase).filter(TaxCase.id == payload.case_id).first()
        if not tc or not cust or tc.customer_id != cust.id:
            raise HTTPException(status_code=403, detail="Cannot link another customer's case.")
    conv = ChatConversation(
        user_id=current_user.id,
        case_id=payload.case_id,
        title=payload.title.strip() or "New Conversation",
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _serialize_conversation(conv, include_messages=True)


@router.get("/conversations/{conv_id}")
def get_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(ChatConversation).filter(ChatConversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if conv.user_id != current_user.id and current_user.role not in ("admin", "super_admin"):
        raise HTTPException(status_code=403, detail="Access denied to another user's conversation.")
    return _serialize_conversation(conv, include_messages=True)


@router.delete("/conversations/{conv_id}")
def delete_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(ChatConversation).filter(ChatConversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot delete another user's conversation.")
    db.delete(conv)
    db.commit()
    return {"message": "Conversation deleted."}


@router.post("/conversations/{conv_id}/messages", status_code=201)
def send_message(
    conv_id: int,
    payload: ChatSendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(ChatConversation).filter(ChatConversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied to another user's conversation.")

    text = payload.content.strip()
    is_first = len(conv.messages) == 0

    user_msg = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=text,
        engine_mode="user",
    )
    db.add(user_msg)
    if is_first or conv.title == "New Conversation":
        conv.title = (text[:52] + "…") if len(text) > 52 else text
    conv.updated_at = utcnow()
    db.flush()

    # Build grounded context from live DB & approved Knowledge Base
    ctx = _build_grounded_context(db, current_user, text, conv.case_id)

    # Multi-turn history for ChatGPT-like continuity
    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    llm_messages = [{"role": m.role, "content": m.content} for m in history_rows[-12:]]

    system_prompt = (
        "You are ARTHIQON AI Assistant, a helpful, concise, enterprise assistant for an Indian "
        "Chartered Accountant (CA) practice management platform.\n"
        f"Current user: {current_user.full_name} (role: {current_user.role}).\n"
        "STRICT RULES:\n"
        "1. Rely strictly on the verified live facts and Knowledge Base snippets below.\n"
        "2. Never invent case statuses, tax numbers, refund amounts, or final statutory tax advice.\n"
        "3. Never ask for Income Tax portal passwords, bank passwords, or OTPs.\n"
        "4. Always state that a qualified CA approves returns before filing.\n"
        "5. Respond clearly with clean Markdown formatting (short paragraphs, bullet lists, bold labels).\n\n"
        "VERIFIED CONTEXT:\n" + ("\n".join(ctx["facts"]) or "No specific records matched.")
    )

    llm_res = llm_client.chat(llm_messages, system_prompt=system_prompt)
    if llm_res["used_llm"] and llm_res["text"]:
        reply_text = llm_res["text"]
        engine_mode = llm_res["engine_mode"]
        model_name = llm_res.get("model", "")
    else:
        reply_text = _build_grounded_fallback_reply(current_user, text, ctx)
        engine_mode = "grounded_fallback"
        model_name = "grounded-kb-rules"

    # Auto-escalate tax notices / disputes into the human Exception Queue
    if ctx["needs_human"]:
        db.add(
            ExceptionTask(
                exception_type="tax_judgment",
                severity="high",
                status="open",
                title=f"Chatbot escalation from {current_user.full_name}",
                reason=text[:300],
                source_entity="chat_conversation",
                source_id=str(conv.id),
                case_id=conv.case_id,
                customer_id=ctx["cust"].id if ctx["cust"] else None,
            )
        )

    assistant_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=reply_text,
        engine_mode=engine_mode,
        model_name=model_name,
        citations=ctx["citations"],
        needs_human=ctx["needs_human"],
    )
    db.add(assistant_msg)
    conv.updated_at = utcnow()
    log_audit(
        db,
        action="ai_chat_message",
        entity_type="chat_conversation",
        entity_id=str(conv.id),
        user=current_user,
        case_id=conv.case_id,
        details={"engine_mode": engine_mode, "needs_human": ctx["needs_human"]},
    )
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return {
        "conversation_id": conv.id,
        "conversation_title": conv.title,
        "user_message": _serialize_message(user_msg),
        "assistant_message": _serialize_message(assistant_msg),
    }
