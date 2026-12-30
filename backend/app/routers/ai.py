from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.llm_client import llm_client
from app.agents.orchestrator import execute_single_agent, run_orchestrated_pipeline
from app.core.database import get_db
from app.core.security import get_current_user, log_audit, require_roles
from app.models.entities import AgentExecution, AIAgentConfig, User
from app.schemas.common import AgentConfigUpdateRequest, AgentRunRequest, PipelineRunRequest

router = APIRouter(prefix="/api/ai", tags=["Multi-Agent AI"])


def _serialize_agent(a: AIAgentConfig) -> dict:
    return {
        "id": a.id,
        "slug": a.slug,
        "name": a.name,
        "short_code": a.short_code,
        "description": a.description,
        "instructions": a.instructions,
        "prompt_version": a.prompt_version,
        "tools": a.tools or [],
        "permissions": a.permissions or [],
        "is_enabled": a.is_enabled,
        "status": "disabled" if not a.is_enabled else a.status,
        "max_retries": a.max_retries,
        "timeout_seconds": a.timeout_seconds,
        "provider": a.provider,
        "model_name": a.model_name,
        "total_executions": a.total_executions,
        "failed_executions": a.failed_executions,
        "avg_latency_ms": a.avg_latency_ms,
        "last_run_at": a.last_run_at.isoformat() if a.last_run_at else None,
    }


@router.get("/status")
def ai_provider_status(current_user: User = Depends(get_current_user)):
    return llm_client.check_status()


@router.get("/overview")
def ai_command_centre_overview(
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "auditor", "admin")),
    db: Session = Depends(get_db),
):
    agents = db.query(AIAgentConfig).all()
    execs = db.query(AgentExecution).order_by(AgentExecution.created_at.desc()).limit(200).all()
    total_tasks = db.query(AgentExecution).count()
    failed = sum(1 for e in execs if e.status == "failed")
    pending_review = sum(1 for e in execs if e.status == "awaiting_approval" and not e.reviewed)
    avg_lat = round(sum(e.latency_ms for e in execs) / len(execs), 1) if execs else 0.0

    # Workflow visualization reflecting real latest execution states
    workflow_order = [
        ("customer_upload", "Customer Upload", "trigger"),
        ("customer_intelligence", "Customer Intel", "agent"),
        ("document_intelligence", "Document Intel", "agent"),
        ("financial_analysis", "Financial Analysis", "agent"),
        ("historical_comparison", "Historical Compare", "agent"),
        ("case_management", "Case Management", "agent"),
        ("tax_workpaper", "Tax Workpaper", "agent"),
        ("notification", "Notification", "agent"),
        ("accountant_review", "Accountant Review", "human"),
        ("ca_approval", "CA Approval", "human"),
    ]
    latest_by_slug = {}
    for e in execs:
        latest_by_slug.setdefault(e.agent_slug, e)
    nodes = []
    for node_id, label, kind in workflow_order:
        if kind == "agent" and node_id in latest_by_slug:
            st = latest_by_slug[node_id].status
            lat = latest_by_slug[node_id].latency_ms
        elif kind == "agent":
            st = "idle"
            lat = 0.0
        else:
            st = "ready"
            lat = 0.0
        nodes.append({"id": node_id, "label": label, "kind": kind, "status": st, "last_latency_ms": lat})

    return {
        "provider_status": llm_client.check_status(),
        "stats": {
            "total_agents": len(agents),
            "active_agents": sum(1 for a in agents if a.is_enabled and a.status == "active"),
            "idle_agents": sum(1 for a in agents if a.is_enabled and a.status == "idle"),
            "disabled_agents": sum(1 for a in agents if not a.is_enabled),
            "failed_executions": failed,
            "tasks_processed": total_tasks,
            "pending_human_review": pending_review,
            "avg_processing_ms": avg_lat,
        },
        "agents": [_serialize_agent(a) for a in agents],
        "workflow_nodes": nodes,
    }


@router.get("/agents")
def list_agents(
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "auditor", "admin")),
    db: Session = Depends(get_db),
):
    return [_serialize_agent(a) for a in db.query(AIAgentConfig).order_by(AIAgentConfig.id.asc()).all()]


@router.get("/agents/{slug}")
def get_agent_detail(
    slug: str,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "auditor", "admin")),
    db: Session = Depends(get_db),
):
    a = db.query(AIAgentConfig).filter(AIAgentConfig.slug == slug).first()
    if not a:
        raise HTTPException(status_code=404, detail="Agent not found.")
    execs = (
        db.query(AgentExecution)
        .filter(AgentExecution.agent_slug == slug)
        .order_by(AgentExecution.created_at.desc())
        .limit(25)
        .all()
    )
    data = _serialize_agent(a)
    data["recent_executions"] = [
        {
            "id": e.id,
            "run_id": e.run_id,
            "case_id": e.case_id,
            "pipeline_name": e.pipeline_name,
            "status": e.status,
            "engine_mode": e.engine_mode,
            "latency_ms": e.latency_ms,
            "requires_human_review": e.requires_human_review,
            "output_summary": e.output_summary,
            "error_message": e.error_message,
            "created_at": e.created_at.isoformat(),
        }
        for e in execs
    ]
    return data


@router.put("/agents/{slug}")
def update_agent_config(
    slug: str,
    payload: AgentConfigUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    a = db.query(AIAgentConfig).filter(AIAgentConfig.slug == slug).first()
    if not a:
        raise HTTPException(status_code=404, detail="Agent not found.")
    changes = {}
    for field in ("is_enabled", "instructions", "prompt_version", "max_retries", "timeout_seconds", "provider", "model_name"):
        val = getattr(payload, field, None)
        if val is not None:
            setattr(a, field, val)
            changes[field] = val
    if payload.is_enabled is False:
        a.status = "disabled"
    elif payload.is_enabled is True and a.status == "disabled":
        a.status = "idle"
    log_audit(db, action="ai_agent_configured", entity_type="ai_agent", entity_id=slug, user=current_user, details=changes)
    db.commit()
    db.refresh(a)
    return _serialize_agent(a)


@router.post("/run")
def run_agent(
    payload: AgentRunRequest,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "admin")),
    db: Session = Depends(get_db),
):
    try:
        rec = execute_single_agent(
            db,
            payload.agent_slug,
            case_id=payload.case_id,
            document_id=payload.document_id,
            query=payload.query,
            email_id=payload.email_id,
            extra=payload.extra,
            triggered_by_name=current_user.full_name,
            triggered_by_role=current_user.role,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "id": rec.id,
        "run_id": rec.run_id,
        "agent_slug": rec.agent_slug,
        "status": rec.status,
        "engine_mode": rec.engine_mode,
        "latency_ms": rec.latency_ms,
        "requires_human_review": rec.requires_human_review,
        "output_summary": rec.output_summary,
        "error_message": rec.error_message,
    }


@router.post("/pipeline/run")
def run_pipeline(
    payload: PipelineRunRequest,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    try:
        return run_orchestrated_pipeline(
            db,
            case_id=payload.case_id,
            document_id=payload.document_id,
            pipeline_name=payload.pipeline_name,
            triggered_by_name=current_user.full_name,
            triggered_by_role=current_user.role,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/executions")
def list_executions(
    agent_slug: str = "",
    status: str = "",
    limit: int = 80,
    current_user: User = Depends(require_roles("support", "accountant", "ca", "operations_manager", "auditor", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(AgentExecution)
    if agent_slug:
        q = q.filter(AgentExecution.agent_slug == agent_slug)
    if status:
        q = q.filter(AgentExecution.status == status)
    rows = q.order_by(AgentExecution.created_at.desc()).limit(limit).all()
    return [
        {
            "id": e.id,
            "run_id": e.run_id,
            "agent_slug": e.agent_slug,
            "pipeline_name": e.pipeline_name,
            "step_order": e.step_order,
            "case_id": e.case_id,
            "document_id": e.document_id,
            "triggered_by_name": e.triggered_by_name,
            "status": e.status,
            "engine_mode": e.engine_mode,
            "latency_ms": e.latency_ms,
            "retry_count": e.retry_count,
            "requires_human_review": e.requires_human_review,
            "reviewed": e.reviewed,
            "input_summary": e.input_summary,
            "output_summary": e.output_summary,
            "error_message": e.error_message,
            "created_at": e.created_at.isoformat(),
        }
        for e in rows
    ]


@router.post("/executions/{exec_id}/retry")
def retry_execution(
    exec_id: int,
    current_user: User = Depends(require_roles("admin", "accountant")),
    db: Session = Depends(get_db),
):
    prev = db.query(AgentExecution).filter(AgentExecution.id == exec_id).first()
    if not prev:
        raise HTTPException(status_code=404, detail="Execution log not found.")
    rec = execute_single_agent(
        db,
        prev.agent_slug,
        case_id=prev.case_id,
        document_id=prev.document_id,
        triggered_by_name=current_user.full_name,
        triggered_by_role=current_user.role,
        retry_count=(prev.retry_count or 0) + 1,
    )
    return {"id": rec.id, "status": rec.status, "latency_ms": rec.latency_ms, "output_summary": rec.output_summary}


@router.post("/executions/{exec_id}/mark-reviewed")
def mark_execution_reviewed(
    exec_id: int,
    current_user: User = Depends(require_roles("accountant", "ca", "admin")),
    db: Session = Depends(get_db),
):
    rec = db.query(AgentExecution).filter(AgentExecution.id == exec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Execution log not found.")
    rec.reviewed = True
    log_audit(db, action="ai_execution_reviewed", entity_type="agent_execution", entity_id=str(rec.id), user=current_user, case_id=rec.case_id)
    db.commit()
    return {"id": rec.id, "reviewed": True}
