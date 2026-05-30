import uuid
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backbone.db.database import get_db_with_rls
from backbone.db.models import AgentTrace

router = APIRouter(prefix="/traces", tags=["Traces"])

@router.get("", response_model=List[Dict[str, Any]])
async def list_agent_traces(
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Retrieve list of agent execution traces for the tenant."""
    tenant_id = request.state.tenant_id
    
    stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_id).order_by(AgentTrace.created_at.desc())
    res = await db.execute(stmt)
    traces = res.scalars().all()
    
    return [
        {
            "id": str(t.id),
            "run_id": str(t.run_id),
            "agent_name": t.agent_name,
            "status": t.status.value,
            "total_tokens": t.total_tokens,
            "total_cost_usd": t.total_cost_usd,
            "latency_ms": t.latency_ms,
            "created_at": t.created_at.isoformat()
        }
        for t in traces
    ]


@router.get("/{trace_id}", response_model=Dict[str, Any])
async def get_agent_trace_details(
    trace_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Get complete step-by-step telemetry execution logs for a trace."""
    tenant_id = request.state.tenant_id
    try:
        trace_uuid = uuid.UUID(trace_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid trace UUID format")

    stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_id, AgentTrace.id == trace_uuid)
    res = await db.execute(stmt)
    trace = res.scalar_one_or_none()
    
    if not trace:
        # Fallback to query by run_id if trace ID is a run_id
        stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_id, AgentTrace.run_id == trace_uuid)
        res = await db.execute(stmt)
        trace = res.scalar_one_or_none()
        
    if not trace:
        raise HTTPException(status_code=404, detail="Agent trace record not found")
        
    return {
        "id": str(trace.id),
        "run_id": str(trace.run_id),
        "agent_name": trace.agent_name,
        "status": trace.status.value,
        "total_tokens": trace.total_tokens,
        "total_cost_usd": trace.total_cost_usd,
        "latency_ms": trace.latency_ms,
        "trigger_input": trace.trigger_input,
        "final_output": trace.final_output,
        "steps": trace.steps,
        "created_at": trace.created_at.isoformat()
    }
