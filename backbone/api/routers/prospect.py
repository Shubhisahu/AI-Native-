import uuid
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, text

from backbone.db.database import get_db_with_rls, async_session
from backbone.db.models import AgentTrace, ICP, TraceStatus

logger = logging.getLogger("prospect_router")

router = APIRouter(prefix="/prospect", tags=["Prospect Loop"])

async def run_pipeline_async(tenant_id: uuid.UUID, icp_id: uuid.UUID, run_id: uuid.UUID):
    """
    Background worker executing the LangGraph agent loop.
    Opens a standalone database session to prevent request session cross-threading issues.
    """
    logger.info(f"Starting async background Prospect pipeline for run {run_id}...")
    
    async with async_session() as session:
        # Enforce multi-tenancy limits for this background task thread.
        # We set is_local=False (session scope) so it survives intermediate commits() inside the LangGraph execution.
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, false);"),
            {"tenant_id": str(tenant_id)}
        )
        
        # 1. Verify ICP exists
        stmt = select(ICP).where(ICP.tenant_id == tenant_id, ICP.id == icp_id)
        res = await session.execute(stmt)
        icp = res.scalar_one_or_none()
        if not icp:
            logger.error(f"Async pipeline aborting: ICP {icp_id} not found.")
            return

        # 2. Register initial AgentTrace status
        start_time = datetime.utcnow()
        trace = AgentTrace(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            agent_name="Prospect Loop",
            run_id=run_id,
            trigger_input={"icp_id": str(icp_id), "started_at": start_time.isoformat()},
            steps=[],
            status=TraceStatus.running
        )
        session.add(trace)
        await session.commit()

        # 3. Instantiate LangGraph Orchestrator and run ainvoke
        from backbone.agents.orchestrator import build_prospect_graph
        graph = build_prospect_graph()
        
        initial_state = {
            "tenant_id": str(tenant_id),
            "icp_id": str(icp_id),
            "run_id": str(run_id),
            "accounts_found": [],
            "contacts_enriched": [],
            "signals_captured": [],
            "value_hypotheses": [],
            "outreach_drafts": [],
            "needs_human_review": [],
            "trace_steps": [],
            "errors": []
        }
        
        try:
            # Pass standalone session in config for use by agent db tools
            config = {"configurable": {"db_session": session}}
            final_state = await graph.ainvoke(initial_state, config=config)
            
            # Recalculate transaction and commit graph database updates
            await session.commit()
            
            # Fetch trace state post run to update completion bounds
            # Reloading session context using session-scoped configuration parameter
            await session.execute(
                text("SELECT set_config('app.current_tenant_id', :tenant_id, false);"),
                {"tenant_id": str(tenant_id)}
            )
            stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_id, AgentTrace.run_id == run_id)
            res = await session.execute(stmt)
            active_trace = res.scalar_one()
            
            end_time = datetime.utcnow()
            latency = int((end_time - start_time).total_seconds() * 1000)
            active_trace.latency_ms = latency
            
            if active_trace.status == TraceStatus.running:
                active_trace.status = TraceStatus.completed
                
            active_trace.final_output = {
                "accounts_found_count": len(final_state.get("accounts_found", [])),
                "contacts_enriched_count": len(final_state.get("contacts_enriched", [])),
                "outreach_drafts_count": len(final_state.get("outreach_drafts", [])),
                "completed_at": end_time.isoformat()
            }
            await session.commit()
            logger.info(f"Async background Prospect pipeline for run {run_id} completed successfully!")
            
        except Exception as e:
            logger.error(f"Fatal error executing async prospect pipeline: {e}", exc_info=True)
            await session.rollback()
            
            # Open direct isolation block to mark trace as failed
            async with async_session() as fail_session:
                await fail_session.execute(
                    text("SELECT set_config('app.current_tenant_id', :tenant_id, false);"),
                    {"tenant_id": str(tenant_id)}
                )
                await fail_session.execute(
                    update(AgentTrace)
                    .where(AgentTrace.tenant_id == tenant_id, AgentTrace.run_id == run_id)
                    .values(status=TraceStatus.failed, final_output={"error": str(e)}, latency_ms=0)
                )
                await fail_session.commit()


@router.post("/run", response_model=Dict[str, Any], status_code=status.HTTP_202_ACCEPTED)
async def trigger_prospect_loop(
    request: Request,
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """
    Trigger a full asynchronous Prospect pipeline run for a specific ICP.
    Returns generated run_id immediately.
    """
    tenant_id = request.state.tenant_id
    icp_id_str = payload.get("icp_id")
    if not icp_id_str:
        raise HTTPException(status_code=400, detail="Missing icp_id in request payload")
        
    try:
        icp_uuid = uuid.UUID(icp_id_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid icp_id UUID format")

    # Verify ICP exists inside tenant scope
    stmt = select(ICP).where(ICP.tenant_id == tenant_id, ICP.id == icp_uuid)
    res = await db.execute(stmt)
    icp = res.scalar_one_or_none()
    
    if not icp:
        raise HTTPException(status_code=404, detail="ICP profile not found")

    run_id = uuid.uuid4()
    
    # Enqueue pipeline execution to background worker threads
    background_tasks.add_task(
        run_pipeline_async, 
        tenant_id, 
        icp_uuid, 
        run_id
    )
    
    return {
        "run_id": str(run_id),
        "status": "queued",
        "message": "Prospect pipeline run has been successfully queued in background"
    }


@router.get("/runs", response_model=List[Dict[str, Any]])
async def list_past_runs(
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """List trace summaries for previous agent loops."""
    tenant_id = request.state.tenant_id
    
    stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_id).order_by(AgentTrace.created_at.desc())
    res = await db.execute(stmt)
    traces = res.scalars().all()
    
    return [
        {
            "run_id": str(t.run_id),
            "agent_name": t.agent_name,
            "status": t.status.value,
            "total_tokens": t.total_tokens,
            "total_cost_usd": t.total_cost_usd,
            "latency_ms": t.latency_ms,
            "trigger_input": t.trigger_input,
            "final_output": t.final_output,
            "created_at": t.created_at.isoformat()
        }
        for t in traces
    ]


@router.get("/runs/{run_id}", response_model=Dict[str, Any])
async def get_run_details(
    run_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Retrieve detailed state and live step trace timeline for a run."""
    tenant_id = request.state.tenant_id
    try:
        run_uuid = uuid.UUID(run_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid run UUID format")

    stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_id, AgentTrace.run_id == run_uuid)
    res = await db.execute(stmt)
    trace = res.scalar_one_or_none()
    
    if not trace:
        raise HTTPException(status_code=404, detail="Agent run trace not found")
        
    return {
        "run_id": str(trace.run_id),
        "agent_name": trace.agent_name,
        "status": trace.status.value,
        "total_tokens": trace.total_tokens,
        "total_cost_usd": trace.total_cost_usd,
        "latency_ms": trace.latency_ms,
        "trigger_input": trace.trigger_input,
        "final_output": trace.final_output,
        "steps": trace.steps, # Live execution step logs
        "created_at": trace.created_at.isoformat()
    }
