import uuid
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from backbone.db.database import get_db_with_rls
from backbone.db.models import Activity, ActivityType, Contact, Account

router = APIRouter(prefix="/outreach", tags=["Outreach Drafts"])

@router.get("", response_model=List[Dict[str, Any]])
async def list_pending_outreach(
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """List all AI outreach drafts pending human review."""
    tenant_id = request.state.tenant_id
    
    # Enforce isolation
    stmt = (
        select(Activity, Contact.first_name, Contact.last_name, Contact.title, Account.name.label("account_name"))
        .join(Contact, Activity.contact_id == Contact.id)
        .join(Account, Activity.account_id == Account.id)
        .where(
            Activity.tenant_id == tenant_id,
            Activity.activity_type == ActivityType.outreach_generated,
            # Query JSONB metadata status
            Activity.metadata_["status"].astext == "pending_review"
        )
        .order_by(Activity.created_at.desc())
    )
    res = await db.execute(stmt)
    results = res.all()
    
    return [
        {
            "id": str(row.Activity.id),
            "account_id": str(row.Activity.account_id),
            "account_name": row.account_name,
            "contact_id": str(row.Activity.contact_id),
            "contact_name": f"{row.first_name} {row.last_name}",
            "contact_title": row.title,
            "subject": row.Activity.subject,
            "body": row.Activity.body,
            "confidence": row.Activity.metadata_.get("confidence", 1.0),
            "value_hypothesis": row.Activity.metadata_.get("value_hypothesis", ""),
            "created_at": row.Activity.created_at.isoformat()
        }
        for row in results
    ]


@router.patch("/{draft_id}/approve", response_model=Dict[str, Any])
async def approve_outreach_draft(
    draft_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Approve a draft. Moves draft to 'approved' and logs an active 'email_sent' event."""
    tenant_id = request.state.tenant_id
    try:
        act_uuid = uuid.UUID(draft_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid draft UUID format")

    stmt = select(Activity).where(
        Activity.tenant_id == tenant_id,
        Activity.id == act_uuid,
        Activity.activity_type == ActivityType.outreach_generated
    )
    res = await db.execute(stmt)
    draft = res.scalar_one_or_none()
    
    if not draft:
        raise HTTPException(status_code=404, detail="Outreach draft not found")

    # Update state to approved in metadata
    meta = dict(draft.metadata_ or {})
    meta["status"] = "approved"
    meta["approved_at"] = datetime.utcnow().isoformat()
    draft.metadata_ = meta

    # Simulate actual sending by logging a new activity log
    email_sent_activity = Activity(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        account_id=draft.account_id,
        contact_id=draft.contact_id,
        actor_type=draft.actor_type,
        actor_id=draft.actor_id,
        activity_type=ActivityType.email_sent,
        subject=draft.subject,
        body=draft.body,
        metadata_={"draft_origin_id": str(draft.id)}
    )
    db.add(email_sent_activity)
    await db.commit()
    
    return {
        "id": str(draft.id),
        "status": "approved",
        "message": "Outreach draft approved and successfully logged as sent email event."
    }


@router.patch("/{draft_id}/edit", response_model=Dict[str, Any])
async def edit_outreach_draft(
    draft_id: str,
    request: Request,
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Edit draft copy (subject / body) inline and transition status."""
    tenant_id = request.state.tenant_id
    try:
        act_uuid = uuid.UUID(draft_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid draft UUID format")

    stmt = select(Activity).where(
        Activity.tenant_id == tenant_id,
        Activity.id == act_uuid,
        Activity.activity_type == ActivityType.outreach_generated
    )
    res = await db.execute(stmt)
    draft = res.scalar_one_or_none()
    
    if not draft:
        raise HTTPException(status_code=404, detail="Outreach draft not found")

    if "subject" in payload:
        draft.subject = payload["subject"]
    if "body" in payload:
        draft.body = payload["body"]

    # Transition metadata status to show it was edited
    meta = dict(draft.metadata_ or {})
    meta["status"] = "edited"
    meta["edited_at"] = datetime.utcnow().isoformat()
    draft.metadata_ = meta

    await db.commit()
    
    return {
        "id": str(draft.id),
        "subject": draft.subject,
        "body": draft.body,
        "status": "edited",
        "message": "Outreach draft successfully updated."
    }


@router.delete("/{draft_id}", response_model=Dict[str, Any])
async def reject_outreach_draft(
    draft_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Reject outreach draft, changing its metadata status to 'rejected'."""
    tenant_id = request.state.tenant_id
    try:
        act_uuid = uuid.UUID(draft_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid draft UUID format")

    stmt = select(Activity).where(
        Activity.tenant_id == tenant_id,
        Activity.id == act_uuid,
        Activity.activity_type == ActivityType.outreach_generated
    )
    res = await db.execute(stmt)
    draft = res.scalar_one_or_none()
    
    if not draft:
        raise HTTPException(status_code=404, detail="Outreach draft not found")

    meta = dict(draft.metadata_ or {})
    meta["status"] = "rejected"
    meta["rejected_at"] = datetime.utcnow().isoformat()
    draft.metadata_ = meta
    
    await db.commit()
    
    return {
        "id": str(draft.id),
        "status": "rejected",
        "message": "Outreach draft rejected and removed from review queues."
    }
