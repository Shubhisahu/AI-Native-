import uuid
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from backbone.db.database import get_db_with_rls
from backbone.db.models import Account, Contact, Signal, AccountStage

router = APIRouter(prefix="/accounts", tags=["Accounts"])

@router.get("", response_model=List[Dict[str, Any]])
async def list_accounts(
    request: Request,
    stage: Optional[AccountStage] = None,
    min_score: Optional[float] = None,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """
    List all accounts for the current tenant.
    Filters: stage, min_score.
    """
    tenant_id = request.state.tenant_id
    
    # Base query: filters automatically enforced at RLS layer, but we add tenant_id to be extra safe
    stmt = select(Account).where(Account.tenant_id == tenant_id)
    
    if stage:
        stmt = stmt.where(Account.stage == stage)
    if min_score is not None:
        stmt = stmt.where(Account.icp_score >= min_score)
        
    stmt = stmt.order_by(Account.icp_score.desc().nulls_last())
    res = await db.execute(stmt)
    accounts = res.scalars().all()
    
    return [
        {
            "id": str(a.id),
            "name": a.name,
            "domain": a.domain,
            "industry": a.industry,
            "headcount": a.headcount,
            "revenue_range": a.revenue_range,
            "hq_country": a.hq_country,
            "hq_city": a.hq_city,
            "icp_score": a.icp_score,
            "icp_score_reason": a.icp_score_reason,
            "stage": a.stage.value,
            "technologies": a.technologies,
            "enriched_at": a.enriched_at.isoformat() if a.enriched_at else None,
            "custom_fields": a.custom_fields,
            "created_at": a.created_at.isoformat()
        }
        for a in accounts
    ]


@router.get("/{account_id}", response_model=Dict[str, Any])
async def get_account_detail(
    account_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Get single account with all associated contacts and intent signals."""
    tenant_id = request.state.tenant_id
    try:
        acct_uuid = uuid.UUID(account_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid account UUID format")

    stmt = select(Account).where(Account.tenant_id == tenant_id, Account.id == acct_uuid)
    res = await db.execute(stmt)
    account = res.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
        
    # Get contacts
    con_stmt = select(Contact).where(Contact.tenant_id == tenant_id, Contact.account_id == acct_uuid)
    con_res = await db.execute(con_stmt)
    contacts = con_res.scalars().all()
    
    # Get signals
    sig_stmt = select(Signal).where(Signal.tenant_id == tenant_id, Signal.account_id == acct_uuid)
    sig_res = await db.execute(sig_stmt)
    signals = sig_res.scalars().all()
    
    return {
        "id": str(account.id),
        "name": account.name,
        "domain": account.domain,
        "industry": account.industry,
        "headcount": account.headcount,
        "revenue_range": account.revenue_range,
        "hq_country": account.hq_country,
        "hq_city": account.hq_city,
        "icp_score": account.icp_score,
        "icp_score_reason": account.icp_score_reason,
        "stage": account.stage.value,
        "technologies": account.technologies,
        "custom_fields": account.custom_fields,
        "contacts": [
            {
                "id": str(c.id),
                "first_name": c.first_name,
                "last_name": c.last_name,
                "email": c.email,
                "title": c.title,
                "seniority": c.seniority.value if c.seniority else None,
                "department": c.department.value if c.department else None,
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


@router.patch("/{account_id}", response_model=Dict[str, Any])
async def update_account(
    account_id: str,
    request: Request,
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Update stage or custom_fields for a specific account."""
    tenant_id = request.state.tenant_id
    try:
        acct_uuid = uuid.UUID(account_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid account UUID format")

    stmt = select(Account).where(Account.tenant_id == tenant_id, Account.id == acct_uuid)
    res = await db.execute(stmt)
    account = res.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    if "stage" in payload:
        try:
            account.stage = AccountStage(payload["stage"])
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid stage. Must be one of: {[e.value for e in AccountStage]}")
            
    if "custom_fields" in payload:
        account.custom_fields = {**account.custom_fields, **payload["custom_fields"]}
        
    await db.commit()
    
    return {
        "id": str(account.id),
        "name": account.name,
        "domain": account.domain,
        "stage": account.stage.value,
        "custom_fields": account.custom_fields,
        "updated_at": account.updated_at.isoformat()
    }
