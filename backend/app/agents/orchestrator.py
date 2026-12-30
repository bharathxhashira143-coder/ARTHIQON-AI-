from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.agents.implementations import DEFAULT_AGENT_SPECS, run_agent_logic
from app.core.security import log_audit
from app.models.entities import (
    AgentExecution,
    AIAgentConfig,
    CaseTimeline,
    TaxCase,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def ensure_default_agents(db: Session) -> None:
    existing = {a.slug for a in db.query(AIAgentConfig).all()}
    for spec in DEFAULT_AGENT_SPECS:
        if spec["slug"] not in existing:
            db.add(AIAgentConfig(**spec))
    db.commit()


def execute_single_agent(
    db: Session,
    agent_slug: str,
    *,
    run_id: Optional[str] = None,
    pipeline_name: str = "single_agent",
    step_order: int = 1,
    case_id: Optional[int] = None,
    document_id: Optional[int] = None,
    query: Optional[str] = None,
    email_id: Optional[int] = None,
    extra: Optional[Dict[str, Any]] = None,
    triggered_by_name: str = "System",
    triggered_by_role: str = "system",
    retry_count: int = 0,
) -> AgentExecution:
    agent_cfg = db.query(AIAgentConfig).filter(AIAgentConfig.slug == agent_slug).first()
    if not agent_cfg:
        raise ValueError(f"Agent '{agent_slug}' is not registered.")
    if not agent_cfg.is_enabled:
        raise RuntimeError(f"Agent '{agent_cfg.name}' is currently disabled by administrator.")

    rid = run_id or f"run-{uuid.uuid4().hex[:12]}"
    exec_rec = AgentExecution(
        run_id=rid,
        agent_slug=agent_slug,
        pipeline_name=pipeline_name,
        step_order=step_order,
        case_id=case_id,
        document_id=document_id,
        triggered_by_name=triggered_by_name,
        triggered_by_role=triggered_by_role,
        status="running",
        retry_count=retry_count,
    )
    agent_cfg.status = "active"
    db.add(exec_rec)
    db.commit()
    db.refresh(exec_rec)

    t0 = time.perf_counter()
    try:
        result = run_agent_logic(
            db,
            agent_cfg,
            case_id=case_id,
            document_id=document_id,
            query=query,
            email_id=email_id,
            extra=extra,
        )
        latency = round((time.perf_counter() - t0) * 1000, 2)
        exec_rec.status = "awaiting_approval" if result.get("requires_human_review") else "completed"
        exec_rec.engine_mode = result.get("engine_mode", "deterministic")
        exec_rec.input_summary = result.get("input_summary", {})
        exec_rec.output_summary = result.get("output_summary", {})
        exec_rec.requires_human_review = bool(result.get("requires_human_review"))
        exec_rec.latency_ms = latency
        exec_rec.completed_at = utcnow()

        # Update rolling stats on agent config
        prev_total = agent_cfg.total_executions or 0
        agent_cfg.total_executions = prev_total + 1
        agent_cfg.avg_latency_ms = round(
            ((agent_cfg.avg_latency_ms or 0.0) * prev_total + latency) / (prev_total + 1), 2
        )
        agent_cfg.status = "idle"
        agent_cfg.last_run_at = utcnow()

        log_audit(
            db,
            action="ai_agent_executed",
            entity_type="agent_execution",
            entity_id=str(exec_rec.id),
            user_email=triggered_by_name,
            user_role=triggered_by_role,
            case_id=case_id,
            details={"agent": agent_slug, "status": exec_rec.status, "latency_ms": latency},
        )
        db.commit()
        db.refresh(exec_rec)
        return exec_rec
    except Exception as exc:
        latency = round((time.perf_counter() - t0) * 1000, 2)
        exec_rec.status = "failed"
        exec_rec.error_message = str(exc)
        exec_rec.latency_ms = latency
        exec_rec.completed_at = utcnow()

        agent_cfg.total_executions = (agent_cfg.total_executions or 0) + 1
        agent_cfg.failed_executions = (agent_cfg.failed_executions or 0) + 1
        agent_cfg.status = "error"
        agent_cfg.last_run_at = utcnow()

        log_audit(
            db,
            action="ai_agent_failed",
            entity_type="agent_execution",
            entity_id=str(exec_rec.id),
            user_email=triggered_by_name,
            user_role=triggered_by_role,
            case_id=case_id,
            details={"agent": agent_slug, "error": str(exc)},
            status_text="failed",
        )
        db.commit()
        db.refresh(exec_rec)
        return exec_rec


def run_orchestrated_pipeline(
    db: Session,
    *,
    case_id: int,
    document_id: Optional[int] = None,
    pipeline_name: str = "document_to_ca_pipeline",
    triggered_by_name: str = "Central Orchestrator",
    triggered_by_role: str = "system",
) -> Dict[str, Any]:
    """Central AI Orchestrator — coordinates specialised agents in a sequential
    state-graph workflow mirroring:
      Customer Intel -> Document Intel -> Financial Analysis ->
      Historical Comparison -> Case Management -> Tax Workpaper -> Notification
    """
    tc = db.query(TaxCase).filter(TaxCase.id == case_id).first()
    if not tc:
        raise ValueError(f"Case id {case_id} not found.")

    run_id = f"pipe-{uuid.uuid4().hex[:10]}"
    steps: List[str] = [
        "customer_intelligence",
        "document_intelligence",
        "financial_analysis",
        "historical_comparison",
        "case_management",
        "tax_workpaper",
        "notification",
    ]

    tc.status = "under_ai_processing"
    db.commit()

    executions: List[Dict[str, Any]] = []
    any_review = False
    any_failed = False

    for idx, slug in enumerate(steps, start=1):
        cfg = db.query(AIAgentConfig).filter(AIAgentConfig.slug == slug).first()
        if not cfg or not cfg.is_enabled:
            executions.append({"agent_slug": slug, "status": "skipped", "reason": "disabled"})
            continue

        rec = execute_single_agent(
            db,
            slug,
            run_id=run_id,
            pipeline_name=pipeline_name,
            step_order=idx,
            case_id=case_id,
            document_id=document_id,
            extra={"customer_id": tc.customer_id},
            triggered_by_name=triggered_by_name,
            triggered_by_role=triggered_by_role,
        )
        if rec.requires_human_review:
            any_review = True
        if rec.status == "failed":
            any_failed = True
        executions.append(
            {
                "id": rec.id,
                "agent_slug": rec.agent_slug,
                "step_order": rec.step_order,
                "status": rec.status,
                "engine_mode": rec.engine_mode,
                "latency_ms": rec.latency_ms,
                "requires_human_review": rec.requires_human_review,
                "output_summary": rec.output_summary,
                "error_message": rec.error_message,
            }
        )

    tc.status = "in_progress"
    tc.progress_percent = max(tc.progress_percent, 65)
    db.add(
        CaseTimeline(
            case_id=tc.id,
            actor_name="ARTHIQON AI Orchestrator",
            actor_role="ai_orchestrator",
            event_type="ai_pipeline_completed",
            message=(
                f"Multi-agent pipeline '{pipeline_name}' ({run_id}) completed across "
                f"{len(executions)} stage(s). Ready for accountant verification."
            ),
            meta={"run_id": run_id, "review_flagged": any_review, "any_failed": any_failed},
        )
    )
    db.commit()

    return {
        "run_id": run_id,
        "pipeline_name": pipeline_name,
        "case_id": case_id,
        "status": "completed_with_errors" if any_failed else "awaiting_human_review" if any_review else "completed",
        "steps": executions,
    }
