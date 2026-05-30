import uuid
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backbone.db.database import get_db_with_rls
from backbone.db.models import Signal, SignalType, Account

router = APIRouter(prefix="/signals", tags=["Signals"])

@router.get("", response_model=List[Dict[str, Any]])
async def list_signals(
    request: Request,
    account_id: Optional[str] = None,
    signal_type: Optional[SignalType] = None,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """
    List all intent signals for the current tenant.
    Filters: account_id, signal_type.
    """
    tenant_id = request.state.tenant_id
    
    # Enforce isolation
    stmt = select(Signal, Account.name.label("account_name"), Account.domain.label("account_domain")).join(
        Account, Signal.account_id == Account.id
    ).where(Signal.tenant_id == tenant_id)
    
    if account_id:
        try:
            acct_uuid = uuid.UUID(account_id)
            stmt = stmt.where(Signal.account_id == acct_uuid)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid account UUID format")
            
    if signal_type:
        stmt = stmt.where(Signal.signal_type == signal_type)
        
    stmt = stmt.order_by(Signal.captured_at.desc())
    res = await db.execute(stmt)
    results = res.all()
    
    return [
        {
            "id": str(row.Signal.id),
            "account_id": str(row.Signal.account_id),
            "account_name": row.account_name,
            "account_domain": row.account_domain,
            "signal_type": row.Signal.signal_type.value,
            "source": row.Signal.source,
            "strength": row.Signal.strength,
            "summary": row.Signal.summary,
            "raw_data": row.Signal.raw_data,
            "captured_at": row.Signal.captured_at.isoformat(),
            "created_at": row.Signal.created_at.isoformat()
        }
        for row in results
    ]
