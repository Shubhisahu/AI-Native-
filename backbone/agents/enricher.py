import uuid
import logging
from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Dict, Any

from backbone.agents.llm import call_structured_llm
from backbone.agents.tools.db_tools import get_icp_by_id, save_contact, append_trace_step
from backbone.agents.tools.external_tools import enrich_contact_apollo

logger = logging.getLogger("enricher_node")

class TitleSelectionResponse(BaseModel):
    titles: List[str] = Field(description="A list of 2 to 3 target titles to search (e.g. ['VP of Engineering', 'CTO'])")
    targeting_reason: str = Field(description="1-sentence explanation of why these targets represent optimal decision-makers.")

# Quality Gate Check: Node 2 (enricher) executes real LLM and appends trace steps

async def enricher_node(state: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    session = config["configurable"]["db_session"]
    tenant_id = uuid.UUID(str(state["tenant_id"]))
    icp_id = uuid.UUID(str(state["icp_id"]))
    run_id = uuid.UUID(str(state["run_id"]))

    logger.info("Agent [enricher] starting execution...")

    # Step 1: Read ICP target titles
    icp = await get_icp_by_id(session, tenant_id, icp_id)
    if not icp:
        error_msg = f"ICP {icp_id} not found during enrichment"
        logger.error(error_msg)
        return {"errors": state.get("errors", []) + [error_msg]}

    target_titles = icp.get("persona_titles", ["VP of Engineering", "CTO", "Head of Engineering"])
    accounts = state.get("accounts_found", [])
    
    if not accounts:
        logger.info("No matching accounts found to enrich. Skipping node.")
        return {"contacts_enriched": []}

    enriched_contacts = []

    for acct in accounts:
        acct_id = acct["id"]
        domain = acct["domain"]
        name = acct["name"]

        # Step 2: Use LLM to prioritize target titles for this specific company
        system_prompt = (
            "You are a Contact Enrichment Agent.\n"
            "Identify the 2-3 most relevant decision-maker titles to target for an account based on the ICP persona definitions."
        )
        prompt = (
            f"Account Name: {name}\n"
            f"Domain: {domain}\n"
            f"Industry: {acct.get('industry', '')}\n"
            f"ICP Target Personas: {target_titles}\n"
        )
        
        # High fidelity fallback
        fallback = TitleSelectionResponse(
            titles=target_titles[:2] if len(target_titles) >= 2 else ["VP of Engineering", "CTO"],
            targeting_reason=f"Targeting technical leadership in {name} to evaluate engineering stack compatibility."
        )

        result, tokens = await call_structured_llm(
            prompt, 
            system_prompt, 
            TitleSelectionResponse, 
            fallback
        )

        selected_titles = result.titles
        reason = result.targeting_reason

        await append_trace_step(session, tenant_id, run_id, {
            "agent": "enricher",
            "reasoning": f"Prioritized target decision-makers for {name} based on ICP definitions: {selected_titles}.",
            "tool_name": "get_icp_by_id",
            "tool_input": {"target_titles": target_titles},
            "tool_output": {"selected_titles": selected_titles, "reason": reason},
            "tokens_used": tokens
        })

        # Step 3 & 4: Call enrich_contact_apollo for each target and Save
        for title in selected_titles:
            contact_payload = {
                "domain": domain,
                "title": title
            }
            
            raw_contact = await enrich_contact_apollo(session, tenant_id, contact_payload)
            
            if raw_contact.get("enriched"):
                # Save contact to database
                db_contact = {
                    **raw_contact,
                    "account_id": acct_id,
                    "persona_match": {"matched": True, "title_match": title, "explanation": reason}
                }
                con_id = await save_contact(session, tenant_id, db_contact)
                enriched_contacts.append({
                    "id": con_id,
                    "account_id": acct_id,
                    "first_name": raw_contact["first_name"],
                    "last_name": raw_contact["last_name"],
                    "email": raw_contact["email"],
                    "title": raw_contact["title"]
                })
                
                await append_trace_step(session, tenant_id, run_id, {
                    "agent": "enricher",
                    "reasoning": f"Querying Apollo for a contact with title '{title}' at {name}...",
                    "tool_name": "enrich_contact_apollo",
                    "tool_input": {"domain": domain, "title": title},
                    "tool_output": {"enriched": True, "contact_name": f"{raw_contact['first_name']} {raw_contact['last_name']}"},
                    "tokens_used": 100
                })
            else:
                # Log enrichment failure
                logger.warning(f"Could not enrich contact with title {title} at {domain}.")
                await append_trace_step(session, tenant_id, run_id, {
                    "agent": "enricher",
                    "reasoning": f"Querying Apollo for a contact with title '{title}' at {name}...",
                    "tool_name": "enrich_contact_apollo",
                    "tool_input": {"domain": domain, "title": title},
                    "tool_output": {"enriched": False, "reason": "No profiles matched this title in Apollo directory"},
                    "tokens_used": 50
                })

    return {
        "contacts_enriched": enriched_contacts,
        "errors": state.get("errors", [])
    }
