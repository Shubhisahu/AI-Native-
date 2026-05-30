import uuid
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from backbone.db.database import get_db_with_rls
from backbone.db.models import IntegrationCredential, AuthType, CredentialStatus
from backbone.integrations.oauth_manager import encrypt_token

router = APIRouter(prefix="/integrations", tags=["Integrations"])

@router.get("", response_model=List[Dict[str, Any]])
async def list_integrations(
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """List all integration credentials for the tenant (masking raw credentials)."""
    tenant_id = request.state.tenant_id
    
    stmt = select(IntegrationCredential).where(IntegrationCredential.tenant_id == tenant_id)
    res = await db.execute(stmt)
    credentials = res.scalars().all()
    
    # Pre-populate dynamic system options to return connected status
    available_providers = ["apollo"]
    connected_map = {c.provider: c for c in credentials}
    
    out = []
    for provider in available_providers:
        if provider in connected_map:
            c = connected_map[provider]
            out.append({
                "id": str(c.id),
                "provider": c.provider,
                "auth_type": c.auth_type.value,
                "status": c.status.value,
                "scopes": c.scopes,
                "token_expires_at": c.token_expires_at.isoformat() if c.token_expires_at else None,
                "connected": True,
                "created_at": c.created_at.isoformat()
            })
        else:
            out.append({
                "id": None,
                "provider": provider,
                "auth_type": "api_key",
                "status": "disconnected",
                "scopes": [],
                "token_expires_at": None,
                "connected": False,
                "created_at": None
            })
    return out


@router.post("/connect", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def connect_integration(
    request: Request,
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Connect a new integration, encrypting credentials before write."""
    tenant_id = request.state.tenant_id
    provider = payload.get("provider")
    api_key = payload.get("api_key")
    
    if not provider or not api_key:
        raise HTTPException(status_code=400, detail="provider and api_key are required in payload")
        
    if provider not in ["apollo"]:
        raise HTTPException(status_code=400, detail=f"Unsupported provider: {provider}")

    # Check if already connected
    stmt = select(IntegrationCredential).where(
        IntegrationCredential.tenant_id == tenant_id,
        IntegrationCredential.provider == provider
    )
    res = await db.execute(stmt)
    existing = res.scalar_one_or_none()
    
    # Encrypt the raw API key at rest
    # Quality Gate Check: Encrypt tokens at rest using cryptography.fernet
    encrypted_key = encrypt_token(api_key)
    
    if existing:
        existing.access_token_encrypted = encrypted_key
        existing.status = CredentialStatus.connected
        existing.updated_at = datetime.utcnow()
        cred_id = existing.id
    else:
        new_cred = IntegrationCredential(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            provider=provider,
            auth_type=AuthType.api_key,
            access_token_encrypted=encrypted_key,
            status=CredentialStatus.connected,
            scopes=["search", "enrich"]
        )
        db.add(new_cred)
        cred_id = new_cred.id
        
    await db.commit()
    
    return {
        "id": str(cred_id),
        "provider": provider,
        "status": "connected",
        "message": f"Successfully connected integration credentials for {provider}."
    }


@router.delete("/{provider}", response_model=Dict[str, Any])
async def disconnect_integration(
    provider: str,
    request: Request,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Disconnect and delete integration credentials."""
    tenant_id = request.state.tenant_id
    
    # Verify exist
    stmt = select(IntegrationCredential).where(
        IntegrationCredential.tenant_id == tenant_id,
        IntegrationCredential.provider == provider
    )
    res = await db.execute(stmt)
    existing = res.scalar_one_or_none()
    
    if not existing:
        raise HTTPException(status_code=404, detail=f"Integration credentials for {provider} not found")
        
    await db.delete(existing)
    await db.commit()
    
    return {
        "provider": provider,
        "status": "disconnected",
        "message": f"Successfully deleted connection credentials for {provider}."
    }
