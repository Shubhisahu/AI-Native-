import uuid
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import select, update, insert, text
from sqlalchemy.orm import selectinload

from backbone.db.models import (
    ICP, Account, Contact, Signal, Activity, AgentTrace, 
    ActivityType, ActorType, TraceStatus, AccountStage
)

logger = logging.getLogger("db_tools")

# Quality Gate Check: Every tool reads/writes to the platform DB
# Every tool accepts tenant_id and enforces isolation by applying WHERE tenant_id = tenant_id

async def get_icp_by_id(session, tenant_id: uuid.UUID, icp_id: uuid.UUID) -> Optional[Dict[str, Any]]:
    """Retrieve an ICP by ID, enforcing tenant boundaries."""
    stmt = select(ICP).where(ICP.tenant_id == tenant_id, ICP.id == icp_id)
    res = await session.execute(stmt)
    icp = res.scalar_one_or_none()
    if not icp:
        return None
    return {
        "id": str(icp.id),
        "name": icp.name,
        "description": icp.description,
        "firmographics": icp.firmographics,
        "persona_titles": icp.persona_titles,
        "intent_signals": icp.intent_signals
    }

async def save_account(session, tenant_id: uuid.UUID, account_data: Dict[str, Any]) -> str:
    """Save or update an Account. Returns account_id."""
    domain = account_data.get("domain")
    if not domain:
        raise ValueError("Domain is required to save account")

    # Check if account already exists for this tenant
    stmt = select(Account).where(Account.tenant_id == tenant_id, Account.domain == domain)
    res = await session.execute(stmt)
    account = res.scalar_one_or_none()

    if not account:
        account = Account(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            name=account_data.get("name", "Unknown Company"),
            domain=domain,
            stage=AccountStage.prospect
        )
        session.add(account)
        logger.info(f"Creating new account for domain {domain}...")
    
    # Update fields
    if "name" in account_data:
        account.name = account_data["name"]
    if "industry" in account_data:
        account.industry = account_data["industry"]
    if "headcount" in account_data:
        account.headcount = account_data["headcount"]
    if "revenue_range" in account_data:
        account.revenue_range = account_data["revenue_range"]
    if "hq_country" in account_data:
        account.hq_country = account_data["hq_country"]
    if "hq_city" in account_data:
        account.hq_city = account_data["hq_city"]
    if "technologies" in account_data:
        account.technologies = account_data["technologies"]
    if "icp_id" in account_data:
        account.icp_id = uuid.UUID(str(account_data["icp_id"])) if account_data["icp_id"] else None
    if "icp_score" in account_data:
        account.icp_score = float(account_data["icp_score"])
    if "icp_score_reason" in account_data:
        account.icp_score_reason = account_data["icp_score_reason"]
    if "stage" in account_data:
        account.stage = account_data["stage"]
    if "enrichment_source" in account_data:
        account.enrichment_source = account_data["enrichment_source"]
        account.enriched_at = datetime.utcnow()
    if "custom_fields" in account_data:
        account.custom_fields = {**account.custom_fields, **account_data["custom_fields"]}
        
    await session.flush()
    return str(account.id)

async def save_contact(session, tenant_id: uuid.UUID, contact_data: Dict[str, Any]) -> str:
    """Save or update a Contact. Returns contact_id."""
    email = contact_data.get("email")
    account_id = contact_data.get("account_id")
    if not account_id:
        raise ValueError("account_id is required to save contact")
        
    # Check if contact already exists by email (or name inside same account if email is missing)
    account_uuid = uuid.UUID(str(account_id))
    contact = None
    if email:
        stmt = select(Contact).where(Contact.tenant_id == tenant_id, Contact.email == email)
        res = await session.execute(stmt)
        contact = res.scalar_one_or_none()
    else:
        first_name = contact_data.get("first_name", "")
        last_name = contact_data.get("last_name", "")
        stmt = select(Contact).where(
            Contact.tenant_id == tenant_id, 
            Contact.account_id == account_uuid,
            Contact.first_name == first_name,
            Contact.last_name == last_name
        )
        res = await session.execute(stmt)
        contact = res.scalar_one_or_none()

    if not contact:
        contact = Contact(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            account_id=account_uuid,
            first_name=contact_data.get("first_name", "Unknown"),
            last_name=contact_data.get("last_name", "Unknown"),
            email=email
        )
        session.add(contact)
        logger.info(f"Creating new contact {contact.first_name} {contact.last_name}...")
        
    # Update fields
    if "first_name" in contact_data:
        contact.first_name = contact_data["first_name"]
    if "last_name" in contact_data:
        contact.last_name = contact_data["last_name"]
    if "email" in contact_data:
        contact.email = contact_data["email"]
    if "phone" in contact_data:
        contact.phone = contact_data["phone"]
    if "title" in contact_data:
        contact.title = contact_data["title"]
    if "seniority" in contact_data:
        contact.seniority = contact_data["seniority"]
    if "department" in contact_data:
        contact.department = contact_data["department"]
    if "linkedin_url" in contact_data:
        contact.linkedin_url = contact_data["linkedin_url"]
    if "twitter_handle" in contact_data:
        contact.twitter_handle = contact_data["twitter_handle"]
    if "persona_match" in contact_data:
        contact.persona_match = contact_data["persona_match"]
    if "enrichment_source" in contact_data:
        contact.enrichment_source = contact_data["enrichment_source"]
        contact.enriched = True
        contact.enriched_at = datetime.utcnow()
    if "custom_fields" in contact_data:
        contact.custom_fields = {**contact.custom_fields, **contact_data["custom_fields"]}
        
    await session.flush()
    return str(contact.id)

async def save_signal(session, tenant_id: uuid.UUID, signal_data: Dict[str, Any]) -> str:
    """Save an Intent Signal. Returns signal_id."""
    account_id = signal_data.get("account_id")
    if not account_id:
        raise ValueError("account_id is required to save signal")
        
    account_uuid = uuid.UUID(str(account_id))
    
    # Signals are historical feed items; we create them fresh
    signal = Signal(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        account_id=account_uuid,
        signal_type=signal_data["signal_type"],
        source=signal_data["source"],
        strength=float(signal_data.get("strength", 0.5)),
        summary=signal_data.get("summary"),
        raw_data=signal_data.get("raw_data", {}),
        captured_at=signal_data.get("captured_at", datetime.utcnow())
    )
    session.add(signal)
    await session.flush()
    return str(signal.id)

async def save_activity(session, tenant_id: uuid.UUID, activity_data: Dict[str, Any]) -> str:
    """Save an Activity log. Returns activity_id."""
    account_id = activity_data.get("account_id")
    if not account_id:
        raise ValueError("account_id is required to save activity")
        
    account_uuid = uuid.UUID(str(account_id))
    contact_id = activity_data.get("contact_id")
    contact_uuid = uuid.UUID(str(contact_id)) if contact_id else None
    
    activity = Activity(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        account_id=account_uuid,
        contact_id=contact_uuid,
        actor_type=activity_data.get("actor_type", ActorType.agent),
        actor_id=activity_data.get("actor_id", "prospect_loop_agent"),
        activity_type=activity_data["activity_type"],
        subject=activity_data["subject"],
        body=activity_data.get("body"),
        metadata_=activity_data.get("metadata", {})
    )
    session.add(activity)
    await session.flush()
    return str(activity.id)

async def save_outreach_draft(session, tenant_id: uuid.UUID, contact_id: str, draft: Dict[str, Any]) -> str:
    """
    Save an AI-generated outreach draft pending review.
    # TODO(next-engineer): If database throughput rises, migrate drafts to a dedicated 
    # 'outreach_drafts' table. For now, storing as an Activity with type 'outreach_generated' 
    # utilizing JSONB metadata is clean, robust, and leverages existing entities.
    """
    contact_uuid = uuid.UUID(contact_id)
    
    # Resolve account_id from contact
    stmt = select(Contact.account_id).where(Contact.tenant_id == tenant_id, Contact.id == contact_uuid)
    res = await session.execute(stmt)
    account_uuid = res.scalar()
    
    if not account_uuid:
        raise ValueError(f"Contact {contact_id} does not map to any valid account")
        
    activity_data = {
        "account_id": account_uuid,
        "contact_id": contact_uuid,
        "actor_type": ActorType.agent,
        "actor_id": "outreach_writer_agent",
        "activity_type": ActivityType.outreach_generated,
        "subject": draft.get("subject", "AI Outreach Draft"),
        "body": draft.get("body", ""),
        "metadata": {
            "status": "pending_review", # pending_review, approved, rejected, edited
            "confidence": float(draft.get("confidence", 1.0)),
            "value_hypothesis": draft.get("value_hypothesis", ""),
            "generated_at": datetime.utcnow().isoformat()
        }
    }
    return await save_activity(session, tenant_id, activity_data)

async def get_account_context(session, tenant_id: uuid.UUID, account_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve full account context including active contacts and recent signals."""
    account_uuid = uuid.UUID(account_id)
    
    # Query account
    stmt = select(Account).where(Account.tenant_id == tenant_id, Account.id == account_uuid)
    res = await session.execute(stmt)
    account = res.scalar_one_or_none()
    if not account:
        return None
        
    # Query contacts
    con_stmt = select(Contact).where(Contact.tenant_id == tenant_id, Contact.account_id == account_uuid)
    con_res = await session.execute(con_stmt)
    contacts = con_res.scalars().all()
    
    # Query signals
    sig_stmt = select(Signal).where(Signal.tenant_id == tenant_id, Signal.account_id == account_uuid)
    sig_res = await session.execute(sig_stmt)
    signals = sig_res.scalars().all()

    return {
        "account": {
            "id": str(account.id),
            "name": account.name,
            "domain": account.domain,
            "industry": account.industry,
            "headcount": account.headcount,
            "revenue_range": account.revenue_range,
            "technologies": account.technologies,
            "icp_score": account.icp_score,
            "icp_score_reason": account.icp_score_reason
        },
        "contacts": [
            {
                "id": str(c.id),
                "first_name": c.first_name,
                "last_name": c.last_name,
                "email": c.email,
                "title": c.title,
                "seniority": c.seniority,
                "department": c.department,
                "linkedin_url": c.linkedin_url
            }
            for c in contacts
        ],
        "signals": [
            {
                "id": str(s.id),
                "signal_type": s.signal_type.value,
                "source": s.source,
                "strength": s.strength,
                "summary": s.summary,
                "captured_at": s.captured_at.isoformat()
            }
            for s in signals
        ]
    }

async def append_trace_step(session, tenant_id: uuid.UUID, run_id: uuid.UUID, step: Dict[str, Any]) -> None:
    """Append a trace log step to the AgentTrace record in real-time."""
    stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_id, AgentTrace.run_id == run_id)
    res = await session.execute(stmt)
    trace = res.scalar_one_or_none()
    
    if not trace:
        # Create a new running trace record if not exists
        trace = AgentTrace(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            agent_name=step.get("agent", "Prospect Loop"),
            run_id=run_id,
            trigger_input={},
            steps=[],
            status=TraceStatus.running
        )
        session.add(trace)
        await session.flush()
        
    # Append the new step to steps list
    current_steps = list(trace.steps or [])
    step_number = len(current_steps) + 1
    new_step = {
        "step_number": step_number,
        "agent": step.get("agent", "unknown"),
        "reasoning": step.get("reasoning", ""),
        "tool_name": step.get("tool_name", ""),
        "tool_input": step.get("tool_input", {}),
        "tool_output": step.get("tool_output", {}),
        "timestamp": step.get("timestamp", datetime.utcnow().isoformat()),
        "tokens_used": int(step.get("tokens_used", 0))
    }
    current_steps.append(new_step)
    trace.steps = current_steps
    
    # Keep running totals updated
    trace.total_tokens += int(step.get("tokens_used", 0))
    # GPT-4o pricing: ~$5.00 / 1M input tokens, ~$15.00 / 1M output tokens. Average $0.000015 per token
    trace.total_cost_usd += float(step.get("tokens_used", 0)) * 0.000015
    
    await session.flush()
