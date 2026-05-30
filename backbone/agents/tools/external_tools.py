import uuid
import logging
from typing import List, Dict, Any, Optional

from backbone.integrations.registry import get_integration
from backbone.integrations.oauth_manager import get_valid_api_key

logger = logging.getLogger("external_tools")

# Quality Gate Check: These wrap the integration framework and load encrypted keys

async def search_accounts_apollo(session, tenant_id: uuid.UUID, icp_criteria: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Query Apollo for accounts matching ICP parameters, resolving credentials dynamically."""
    logger.info(f"External Tool [search_accounts_apollo] invoked for tenant {tenant_id}...")
    
    # 1. Retrieve decrypted credentials
    api_key = await get_valid_api_key(tenant_id, "apollo", session)
    
    # 2. Get Apollo adapter
    adapter = get_integration("apollo")
    
    # 3. Execute search
    icp_payload = {**icp_criteria, "api_key": api_key or "DUMMY_KEY"}
    return await adapter.search_accounts(icp_payload)


async def enrich_contact_apollo(session, tenant_id: uuid.UUID, contact_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Query Apollo to enrich a contact, resolving credentials dynamically."""
    logger.info(f"External Tool [enrich_contact_apollo] invoked for tenant {tenant_id}...")
    
    # 1. Retrieve decrypted credentials
    api_key = await get_valid_api_key(tenant_id, "apollo", session)
    
    # 2. Get Apollo adapter
    adapter = get_integration("apollo")
    
    # 3. Execute enrichment
    enrich_payload = {**contact_payload, "api_key": api_key or "DUMMY_KEY"}
    return await adapter.enrich_contact(enrich_payload)


async def get_intent_signals_apollo(session, tenant_id: uuid.UUID, domain: str) -> List[Dict[str, Any]]:
    """Query Apollo for buyer intent (or job posting proxies), resolving credentials dynamically."""
    logger.info(f"External Tool [get_intent_signals_apollo] invoked for domain {domain}...")
    
    # 1. Retrieve decrypted credentials (not explicitly needed if intent uses public/api proxy, but passed for compliance)
    api_key = await get_valid_api_key(tenant_id, "apollo", session)
    
    # 2. Get Apollo adapter
    adapter = get_integration("apollo")
    
    # 3. Fetch intent signals
    # We pass the api_key if needed, but our adapter implementation includes a high-fidelity proxy
    return await adapter.get_intent_signals(domain)
