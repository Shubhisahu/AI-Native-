import uuid
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backbone.db.database import get_db_with_rls
from backbone.db.models import Contact, ContactSeniority, ContactDepartment

router = APIRouter(prefix="/contacts", tags=["Contacts"])

@router.get("", response_model=List[Dict[str, Any]])
async def list_contacts(
    request: Request,
    account_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db_with_rls)
):
    """List all contacts for the tenant, optional filter by account_id."""
    tenant_id = request.state.tenant_id
    
    stmt = select(Contact).where(Contact.tenant_id == tenant_id)
    if account_id:
        try:
            acct_uuid = uuid.UUID(account_id)
            stmt = stmt.where(Contact.account_id == acct_uuid)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid account UUID format")
            
    stmt = stmt.order_by(Contact.last_name.asc(), Contact.first_name.asc())
    res = await db.execute(stmt)
    contacts = res.scalars().all()
    
    return [
        {
            "id": str(c.id),
            "account_id": str(c.account_id),
            "first_name": c.first_name,
            "last_name": c.last_name,
            "email": c.email,
            "phone": c.phone,
            "title": c.title,
            "seniority": c.seniority.value if c.seniority else None,
            "department": c.department.value if c.department else None,
            "linkedin_url": c.linkedin_url,
            "twitter_handle": c.twitter_handle,
            "enriched": c.enriched,
            "custom_fields": c.custom_fields,
            "created_at": c.created_at.isoformat()
        }
        for c in contacts
    ]


@router.patch("/{contact_id}", response_model=Dict[str, Any])
async def update_contact(
    contact_id: str,
    request: Request,
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db_with_rls)
):
    """Update contact attributes or custom fields."""
    tenant_id = request.state.tenant_id
    try:
        con_uuid = uuid.UUID(contact_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid contact UUID format")

    stmt = select(Contact).where(Contact.tenant_id == tenant_id, Contact.id == con_uuid)
    res = await db.execute(stmt)
    contact = res.scalar_one_or_none()
    
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    # Update basic fields if provided
    if "first_name" in payload:
        contact.first_name = payload["first_name"]
    if "last_name" in payload:
        contact.last_name = payload["last_name"]
    if "email" in payload:
        contact.email = payload["email"]
    if "phone" in payload:
        contact.phone = payload["phone"]
    if "title" in payload:
        contact.title = payload["title"]
    if "linkedin_url" in payload:
        contact.linkedin_url = payload["linkedin_url"]
        
    if "seniority" in payload:
        try:
            contact.seniority = ContactSeniority(payload["seniority"]) if payload["seniority"] else None
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid seniority value")
            
    if "department" in payload:
        try:
            contact.department = ContactDepartment(payload["department"]) if payload["department"] else None
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid department value")

    if "custom_fields" in payload:
        contact.custom_fields = {**contact.custom_fields, **payload["custom_fields"]}
        
    await db.commit()
    
    return {
        "id": str(contact.id),
        "first_name": contact.first_name,
        "last_name": contact.last_name,
        "email": contact.email,
        "title": contact.title,
        "custom_fields": contact.custom_fields,
        "updated_at": contact.updated_at.isoformat()
    }
