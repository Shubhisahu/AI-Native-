import uuid
import logging
from typing import TypedDict, List, Dict, Any, Optional
from sqlalchemy import update

from langgraph.graph import StateGraph, END

# Import Nodes
from backbone.agents.icp_matcher import icp_matcher_node
from backbone.agents.enricher import enricher_node
from backbone.agents.signal_analyst import signal_analyst_node
from backbone.agents.outreach_writer import outreach_writer_node
from backbone.agents.tools.db_tools import append_trace_step
from backbone.db.models import AgentTrace, TraceStatus

logger = logging.getLogger("orchestrator")

# Quality Gate Check: Graph State Schema

class ProspectState(TypedDict):
    tenant_id: str
    icp_id: str
    run_id: str                    # AgentTrace run_id
    accounts_found: list[dict]     # Account dicts with IDs
    contacts_enriched: list[dict]  # Contact dicts with IDs
    signals_captured: list[dict]   # Signal dicts
    value_hypotheses: list[dict]   # Per-account hypotheses
    outreach_drafts: list[dict]    # Per-contact outreach drafts
    needs_human_review: list[str]  # Account IDs flagged for review
    trace_steps: list[dict]        # Running log of all steps
    errors: list[str]


async def human_review_gate_node(state: ProspectState, config: Dict[str, Any]) -> Dict[str, Any]:
    """Human Review Gate node: marks the AgentTrace run as needing human intervention."""
    session = config["configurable"]["db_session"]
    tenant_id = uuid.UUID(str(state["tenant_id"]))
    run_id = uuid.UUID(str(state["run_id"]))

    logger.info(f"LangGraph entering human review gate for run {run_id}...")
    
    # Update AgentTrace record status to needs_review
    await session.execute(
        update(AgentTrace)
        .where(AgentTrace.tenant_id == tenant_id, AgentTrace.run_id == run_id)
        .values(status=TraceStatus.needs_review)
    )
    
    await append_trace_step(session, tenant_id, run_id, {
        "agent": "human_review_gate",
        "reasoning": "Platform flagged specific high-value accounts or low-confidence email drafts for manual inspection.",
        "tool_name": "human_review_gate",
        "tool_input": {"needs_human_review": state.get("needs_human_review", [])},
        "tool_output": {"status": "needs_review"},
        "tokens_used": 10
    })
    
    return {}


def build_prospect_graph():
    """Wire and compile the stateful multi-step LangGraph agent graph."""
    graph = StateGraph(ProspectState)

    # Add Nodes
    graph.add_node("icp_matcher", icp_matcher_node)
    graph.add_node("enricher", enricher_node)
    graph.add_node("signal_analyst", signal_analyst_node)
    graph.add_node("outreach_writer", outreach_writer_node)
    graph.add_node("human_review_gate", human_review_gate_node)

    # Set Edges
    graph.set_entry_point("icp_matcher")
    graph.add_edge("icp_matcher", "enricher")
    graph.add_edge("enricher", "signal_analyst")
    graph.add_edge("signal_analyst", "outreach_writer")
    
    # Conditional Routing: Route to human review gate if flagged, otherwise end pipeline
    graph.add_conditional_edges(
        "outreach_writer",
        lambda state: "human_review_gate" if state.get("needs_human_review") else END,
        {"human_review_gate": "human_review_gate", END: END}
    )
    graph.add_edge("human_review_gate", END)

    return graph.compile()
