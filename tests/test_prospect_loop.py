import asyncio
import uuid
import pytest
from unittest.mock import patch, MagicMock

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select, text

from backbone.db.models import Base, Tenant, ICP, Account, Contact, Signal, Activity, AgentTrace
from backbone.agents.orchestrator import build_prospect_graph

# Setup temporary SQLite database for testing, or standard test DB
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture
async def test_session():
    """Fixture supplying an isolated test database session in-memory."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    async with async_session() as session:
        # Seed test Tenant and ICP
        tenant_uuid = uuid.UUID("e98f0290-781a-464a-bd5c-ee7a8927dc00")
        icp_uuid = uuid.UUID("5058ec0e-a3ab-41c3-8889-4977cc4bcf54")
        
        tenant = Tenant(id=tenant_uuid, name="Test Tenant", slug="test_tenant")
        session.add(tenant)
        
        icp = ICP(
            id=icp_uuid,
            tenant_id=tenant_uuid,
            name="SaaS Targets",
            firmographics={"headcount_min": 50, "headcount_max": 200, "industries": ["Software"]},
            persona_titles=["VP of Engineering", "CTO"]
        )
        session.add(icp)
        await session.commit()
        
        yield session
        
    await engine.dispose()


@pytest.mark.asyncio
@patch("backbone.agents.llm.call_structured_llm")
@patch("backbone.agents.tools.external_tools.get_valid_api_key")
async def test_full_prospect_loop(mock_key, mock_llm_call, test_session):
    """
    Test 1: Full Prospect loop integration test
    Mocks LLM and external API results, triggers graph execution, and asserts GTM tables state.
    """
    tenant_uuid = uuid.UUID("e98f0290-781a-464a-bd5c-ee7a8927dc00")
    icp_uuid = uuid.UUID("5058ec0e-a3ab-41c3-8889-4977cc4bcf54")
    run_uuid = uuid.uuid4()
    
    # 1. Mock decrypted Apollo key to dummy
    mock_key.return_value = "MOCK_APOLLO_API_KEY"

    # 2. Mock LLM call to return high-fit scores and content
    from backbone.agents.icp_matcher import MatchScoreResponse
    from backbone.agents.enricher import TitleSelectionResponse
    from backbone.agents.signal_analyst import SignalSynthesisResponse
    from backbone.agents.outreach_writer import OutreachDraftResponse
    
    # Setup mock sequences for each agent step call
    class MockStructuredOutputs:
        def __init__(self):
            self.calls = 0
        
        async def call(self, prompt, sys_prompt, model, fallback):
            self.calls += 1
            if model == MatchScoreResponse:
                return MatchScoreResponse(score=90, reason="Strong match headcount 120 and React stack"), 100
            elif model == TitleSelectionResponse:
                return TitleSelectionResponse(titles=["VP of Engineering"], targeting_reason="Target engineering lead"), 100
            elif model == SignalSynthesisResponse:
                return SignalSynthesisResponse(summary="Recent hires for developer signals represent growth.", intent_strength=0.85), 100
            elif model == OutreachDraftResponse:
                return OutreachDraftResponse(
                    subject="Audits at Stripe", 
                    body="I noticed Stripe is actively recruiting engineers. We automate compliance directly in React.",
                    value_hypothesis="Automates checkout compliance",
                    confidence=0.92
                ), 100
            return fallback, 10
            
    mock_orchestrator = MockStructuredOutputs()
    mock_llm_call.side_effect = mock_orchestrator.call

    # 3. Build and execute graph
    graph = build_prospect_graph()
    
    initial_state = {
        "tenant_id": str(tenant_uuid),
        "icp_id": str(icp_uuid),
        "run_id": str(run_uuid),
        "accounts_found": [],
        "contacts_enriched": [],
        "signals_captured": [],
        "value_hypotheses": [],
        "outreach_drafts": [],
        "needs_human_review": [],
        "trace_steps": [],
        "errors": []
    }
    
    config = {"configurable": {"db_session": test_session}}
    final_state = await graph.ainvoke(initial_state, config=config)
    
    # 4. Assert GTM entities are saved cleanly in the DB
    # Assert accounts saved
    acct_stmt = select(Account).where(Account.tenant_id == tenant_uuid)
    acct_res = await test_session.execute(acct_stmt)
    accounts = acct_res.scalars().all()
    assert len(accounts) > 0
    assert accounts[0].icp_score == 90
    
    # Assert contacts enriched and saved
    con_stmt = select(Contact).where(Contact.tenant_id == tenant_uuid)
    con_res = await test_session.execute(con_stmt)
    contacts = con_res.scalars().all()
    assert len(contacts) > 0
    assert contacts[0].first_name is not None
    
    # Assert signals saved
    sig_stmt = select(Signal).where(Signal.tenant_id == tenant_uuid)
    sig_res = await test_session.execute(sig_stmt)
    signals = sig_res.scalars().all()
    assert len(signals) > 0
    
    # Assert outreach drafts logged in Activity table
    act_stmt = select(Activity).where(Activity.tenant_id == tenant_uuid, Activity.activity_type == ActivityType.outreach_generated)
    act_res = await test_session.execute(act_stmt)
    drafts = act_res.scalars().all()
    assert len(drafts) > 0
    assert drafts[0].subject == "Audits at Stripe"
    
    # Assert AgentTrace record compiles step telemetry
    trace_stmt = select(AgentTrace).where(AgentTrace.tenant_id == tenant_uuid, AgentTrace.run_id == run_uuid)
    trace_res = await test_session.execute(trace_stmt)
    trace = trace_res.scalar_one_or_none()
    assert trace is not None
    assert len(trace.steps) >= 4 # icp_matcher, enricher, signal_analyst, outreach_writer
