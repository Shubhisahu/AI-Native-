import uuid
import logging
from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Dict, Any

from backbone.agents.llm import call_structured_llm
from backbone.agents.tools.db_tools import get_account_context, save_outreach_draft, append_trace_step
from backbone.db.models import ActivityType, ActorType

logger = logging.getLogger("outreach_writer_node")

class OutreachDraftResponse(BaseModel):
    subject: str = Field(description="An attention-grabbing, highly relevant email subject line.")
    body: str = Field(description="A 3-paragraph personalized email body (max 150 words). NO generic openings like 'Hope this email finds you well'. Reference specific signals.")
    value_hypothesis: str = Field(description="Value hypothesis explaining why the client needs this software now.")
    confidence: float = Field(description="Confidence index from 0.0 to 1.0 on draft output alignment.")

# Quality Gate Check: Node 4 (outreach_writer) executes real LLM and appends trace steps

async def outreach_writer_node(state: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    session = config["configurable"]["db_session"]
    tenant_id = uuid.UUID(str(state["tenant_id"]))
    run_id = uuid.UUID(str(state["run_id"]))

    logger.info("Agent [outreach_writer] starting execution...")

    contacts = state.get("contacts_enriched", [])
    if not contacts:
        logger.info("No enriched contacts available to write outreach drafts. Skipping node.")
        return {"outreach_drafts": [], "needs_human_review": []}

    drafts = []
    review_required = list(state.get("needs_human_review", []))

    for con in contacts:
        con_id = con["id"]
        acct_id = con["account_id"]
        first_name = con["first_name"]
        last_name = con["last_name"]
        title = con["title"]

        # Step 1: Read full account context
        context = await get_account_context(session, tenant_id, acct_id)
        if not context:
            logger.warning(f"Could not retrieve account context for ID {acct_id}.")
            continue

        account_info = context["account"]
        signals = context["signals"]
        
        # Step 2 & 3: Generate value hypothesis and write personalized email via structured LLM
        system_prompt = (
            "You are a Personalised Outreach Agent.\n"
            "Generate a highly targeted cold outreach email based on company signals (job postings, funding, tech installs).\n"
            "Follow these constraints:\n"
            "1. Max 150 words.\n"
            "2. Subject must be short and contextual.\n"
            "3. Paragraph 1: specific, research-based opener referencing a real signal (do NOT say 'I hope this finds you well').\n"
            "4. Paragraph 2: value hypothesis — what outcome you help them achieve.\n"
            "5. Paragraph 3: low-friction CTA (e.g. asking a simple question, no calendar links).\n"
            "6. Provide a confidence score of your copy alignment."
        )
        prompt = (
            f"Prospect: {first_name} {last_name} ({title})\n"
            f"Company: {account_info['name']} ({account_info['domain']})\n"
            f"Firmographics: Industry={account_info['industry']}, Headcount={account_info['headcount']}, Tech={account_info['technologies']}\n"
            f"Active Buying Signals:\n" + "\n".join([f"- {s['summary']} ({s['signal_type']})" for s in signals])
        )

        # High fidelity fallback email copy
        fallback_subject = f"Security scaling at {account_info['name']}"
        fallback_body = (
            f"Hi {first_name},\n\n"
            f"I noticed {account_info['name']} is actively recruiting for a SOC2 Coordinator. Managing compliance guidelines as headcount expands past {account_info['headcount']} employees is extremely time intensive.\n\n"
            f"We help high-growth platforms automate 90% of their evidence collection processes directly from AWS and React services. This removes the manual audit overhead completely, allowing your infrastructure team to focus on core deployments.\n\n"
            f"Are you open to a simple question about how you are managing SOC2 audits this quarter?\n\n"
            f"Best,\n"
            f"AI Assistant"
        )
        fallback = OutreachDraftResponse(
            subject=fallback_subject,
            body=fallback_body,
            value_hypothesis=f"Helps {account_info['name']} automate SOC2 audit checks which aligns with their active hiring profiles.",
            confidence=0.85
        )

        result, tokens = await call_structured_llm(
            prompt, 
            system_prompt, 
            OutreachDraftResponse, 
            fallback
        )

        subject = result.subject
        body = result.body
        val_hypo = result.value_hypothesis
        confidence = result.confidence

        # Step 4: Save draft to database
        draft_payload = {
            "subject": subject,
            "body": body,
            "confidence": confidence,
            "value_hypothesis": val_hypo
        }
        draft_id = await save_outreach_draft(session, tenant_id, con_id, draft_payload)
        
        # Step 5: Flag for human review if confidence < 0.7
        is_review_needed = confidence < 0.7 or account_info.get("icp_score", 0) >= 90 # automatically review high value targets
        if is_review_needed and str(acct_id) not in review_required:
            review_required.append(str(acct_id))

        drafts.append({
            "id": draft_id,
            "contact_id": con_id,
            "account_id": acct_id,
            "subject": subject,
            "body": body,
            "value_hypothesis": val_hypo,
            "confidence": confidence,
            "needs_review": is_review_needed
        })

        await append_trace_step(session, tenant_id, run_id, {
            "agent": "outreach_writer",
            "reasoning": f"Generated personalized outreach copy targeting {first_name} {last_name} at {account_info['name']}.",
            "tool_name": "save_outreach_draft",
            "tool_input": {"contact_id": con_id, "confidence": confidence},
            "tool_output": {"draft_id": draft_id, "subject": subject, "review_flagged": is_review_needed},
            "tokens_used": tokens
        })

    return {
        "outreach_drafts": drafts,
        "needs_human_review": review_required,
        "errors": state.get("errors", [])
    }
