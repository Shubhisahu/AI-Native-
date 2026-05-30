import uuid
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backbone.db.database import get_db_with_rls
from backbone.db.models import ICP

router = APIRouter(prefix="/icps", tags=["Ideal Customer Profiles"])

@router.get("", response_model=List[Dict[str, Any]])
async def list_icps(
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Retrieve all Ideal Customer Profiles defined for the tenant."""
    tenant_id = request.state.tenant_id
    
    stmt = select(ICP).where(ICP.tenant_id == tenant_id).order_by(ICP.created_at.desc())
    res = await db.execute(stmt)
    icps = res.scalars().all()
    
    return [
        {
            "id": str(i.id),
            "name": i.name,
            "description": i.description,
            "firmographics": i.firmographics,
            "persona_titles": i.persona_titles,
            "intent_signals": i.intent_signals,
            "created_at": i.created_at.isoformat(),
            "updated_at": i.updated_at.isoformat()
        }
        for i in icps
    ]


@router.post("", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def create_icp(
    request: Request,
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Define a new Ideal Customer Profile (ICP) for the tenant."""
    tenant_id = request.state.tenant_id
    name = payload.get("name")
    
    if not name:
        raise HTTPException(status_code=400, detail="name is required in payload")
        
    new_icp = ICP(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        name=name,
        description=payload.get("description"),
        firmographics=payload.get("firmographics", {}),
        persona_titles=payload.get("persona_titles", []),
        intent_signals=payload.get("intent_signals", [])
    )
    
    db.add(new_icp)
    await db.commit()
    
    return {
        "id": str(new_icp.id),
        "name": new_icp.name,
        "message": "Ideal Customer Profile created successfully."
    }


@router.put("/{icp_id}", response_model=Dict[str, Any])
async def update_icp(
    icp_id: str,
    request: Request,
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Modify details of an existing ICP profile."""
    tenant_id = request.state.tenant_id
    try:
        icp_uuid = uuid.UUID(icp_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ICP UUID format")

    stmt = select(ICP).where(ICP.tenant_id == tenant_id, ICP.id == icp_uuid)
    res = await db.execute(stmt)
    icp = res.scalar_one_or_none()
    
    if not icp:
        raise HTTPException(status_code=404, detail="Ideal Customer Profile not found")

    if "name" in payload:
        icp.name = payload["name"]
    if "description" in payload:
        icp.description = payload["description"]
    if "firmographics" in payload:
        icp.firmographics = payload["firmographics"]
    if "persona_titles" in payload:
        icp.persona_titles = payload["persona_titles"]
    if "intent_signals" in payload:
        icp.intent_signals = payload["intent_signals"]
        
    await db.commit()
    
    return {
        "id": str(icp.id),
        "name": icp.name,
        "message": "Ideal Customer Profile updated successfully."
    }
