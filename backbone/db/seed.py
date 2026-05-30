import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
import os
import sys
import uuid
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import text

# Add current directory to path so we can import backbone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backbone.db.models import (
    Base, Tenant, ICP, Account, Contact, Opportunity, Signal, Activity, AgentTrace, 
    IntegrationCredential, AccountStage, ContactSeniority, ContactDepartment, 
    OpportunityStage, SignalType, ActorType, ActivityType, TraceStatus, AuthType, CredentialStatus
)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://gtm:gtm_password@localhost:5432/gtm_platform")

# Deterministic UUIDs
TENANT_ID = uuid.UUID("e98f0290-781a-464a-bd5c-ee7a8927dc00")
ICP_SAAS_ID = uuid.UUID("5058ec0e-a3ab-41c3-8889-4977cc4bcf54")
ICP_FINTECH_ID = uuid.UUID("b78ad04f-9e79-4d6d-8a2b-2e92c2627e7f")

async def seed_data():
    print(f"Connecting to database at {DATABASE_URL}...")
    engine = create_async_engine(DATABASE_URL, echo=True)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        print("Ensuring tables exist...")
        await conn.run_sync(Base.metadata.create_all)
        
        # Enable Row-Level Security policies on startup
        print("Enabling RLS on tables...")
        tables = ["icps", "accounts", "contacts", "opportunities", "signals", "activities", "agent_traces", "integration_credentials"]
        for table in tables:
            await conn.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;"))
            await conn.execute(text(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};"))
            await conn.execute(text(
                f"CREATE POLICY tenant_isolation_policy ON {table} "
                f"USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);"
            ))

    async with async_session() as session:
        # Quality Gate Check: Enforce multi-tenancy at ORM/Session level
        # Set app.current_tenant_id so the seeder queries can bypass RLS restrictions
        await session.execute(text(f"SET LOCAL app.current_tenant_id = '{TENANT_ID}';"))

        # 1. Tenant
        tenant = await session.get(Tenant, TENANT_ID)
        if not tenant:
            tenant = Tenant(
                id=TENANT_ID,
                name="Acme Corp",
                slug="acme",
                plan="enterprise",
                settings={"openai_model": "gpt-4o", "enrichment_source": "apollo"}
            )
            session.add(tenant)
            await session.flush()
            print("Seeded Tenant: Acme Corp")
        else:
            print("Tenant already exists, skipping...")

        # 2. Integration Credentials (mock Apollo key for seeding)
        # Using a dummy encrypted API key for demo purposes
        cred = await session.execute(
            text("SELECT id FROM integration_credentials WHERE tenant_id = :tid AND provider = :p"),
            {"tid": TENANT_ID, "p": "apollo"}
        )
        if not cred.first():
            apollo_credential = IntegrationCredential(
                id=uuid.uuid4(),
                tenant_id=TENANT_ID,
                provider="apollo",
                auth_type=AuthType.api_key,
                access_token_encrypted="gAAAAABmWS5z-DUMMY-APOLLO-KEY-ENCRYPTED-1234567890=", # fernet-like stub
                status=CredentialStatus.connected,
                scopes=["search", "enrich"]
            )
            session.add(apollo_credential)
            print("Seeded Apollo Integration Credentials")

        # 3. Ideal Customer Profiles (ICPs)
        icp_saas = await session.get(ICP, ICP_SAAS_ID)
        if not icp_saas:
            icp_saas = ICP(
                id=ICP_SAAS_ID,
                tenant_id=TENANT_ID,
                name="Mid-market SaaS",
                description="Software-as-a-Service companies in North America, 50-500 employees, using React or AWS.",
                firmographics={
                    "industries": ["Software", "SaaS", "Technology", "Internet"],
                    "headcount_min": 50,
                    "headcount_max": 500,
                    "revenue_min": 5000000,
                    "revenue_max": 50000000,
                    "geographies": ["US", "CA"],
                    "technologies": ["React", "AWS", "PostgreSQL"]
                },
                persona_titles=["VP of Engineering", "Head of Engineering", "CTO", "Director of Engineering"],
                intent_signals=[
                    {"type": "job_posting", "min_strength": 0.6},
                    {"type": "tech_install", "min_strength": 0.5}
                ]
            )
            session.add(icp_saas)
            print("Seeded ICP: Mid-market SaaS")

        icp_fintech = await session.get(ICP, ICP_FINTECH_ID)
        if not icp_fintech:
            icp_fintech = ICP(
                id=ICP_FINTECH_ID,
                tenant_id=TENANT_ID,
                name="Enterprise FinTech",
                description="Financial technology platforms with 1,000+ employees and strong security compliance requirements.",
                firmographics={
                    "industries": ["Financial Services", "Fintech", "Banking", "Insurance"],
                    "headcount_min": 1000,
                    "headcount_max": 10000,
                    "revenue_min": 100000000,
                    "revenue_max": 1000000000,
                    "geographies": ["US", "GB", "DE"],
                    "technologies": ["Kubernetes", "PCI-DSS", "Java"]
                },
                persona_titles=["Chief Information Security Officer", "CISO", "VP of Security", "Head of Infrastructure"],
                intent_signals=[
                    {"type": "funding", "min_strength": 0.7},
                    {"type": "web_visit", "min_strength": 0.6}
                ]
            )
            session.add(icp_fintech)
            print("Seeded ICP: Enterprise FinTech")

        # 4. Accounts (12 Accounts)
        accounts_data = [
            # SaaS Accounts
            {"name": "Stripe", "domain": "stripe.com", "headcount": 450, "industry": "SaaS", "score": 92, "reason": "Perfect industry, headcount 450, uses AWS and React.", "icp": ICP_SAAS_ID},
            {"name": "Slack", "domain": "slack.com", "headcount": 350, "industry": "Software", "score": 88, "reason": "Headcount in target range, uses React heavily.", "icp": ICP_SAAS_ID},
            {"name": "Zoom", "domain": "zoom.us", "headcount": 480, "industry": "Technology", "score": 85, "reason": "North American tech firm with 480 staff.", "icp": ICP_SAAS_ID},
            {"name": "HubSpot", "domain": "hubspot.com", "headcount": 220, "industry": "SaaS", "score": 79, "reason": "SaaS with 220 employees. High match score.", "icp": ICP_SAAS_ID},
            {"name": "Retool", "domain": "retool.com", "headcount": 120, "industry": "Software", "score": 75, "reason": "Fits mid-market criteria perfectly, uses PostgreSQL.", "icp": ICP_SAAS_ID},
            {"name": "Figma", "domain": "figma.com", "headcount": 280, "industry": "Internet", "score": 90, "reason": "Perfect mid-market profile with fast growth.", "icp": ICP_SAAS_ID},
            {"name": "Vercel", "domain": "vercel.com", "headcount": 80, "industry": "Technology", "score": 68, "reason": "Near bottom end of headcount, but strong tech stack match.", "icp": ICP_SAAS_ID},
            
            # FinTech Accounts
            {"name": "Revolut", "domain": "revolut.com", "headcount": 6500, "industry": "Fintech", "score": 95, "reason": "Enterprise size, UK/EU operations, highly active tech stack.", "icp": ICP_FINTECH_ID},
            {"name": "Plaid", "domain": "plaid.com", "headcount": 1200, "industry": "Financial Services", "score": 89, "reason": "Fits 1,000+ headcount bracket, high intent signals.", "icp": ICP_FINTECH_ID},
            {"name": "Adyen", "domain": "adyen.com", "headcount": 2500, "industry": "Banking", "score": 82, "reason": "Large financial operations using enterprise Java.", "icp": ICP_FINTECH_ID},
            {"name": "Robinhood", "domain": "robinhood.com", "headcount": 3100, "industry": "Fintech", "score": 87, "reason": "Large fintech firm with security focus.", "icp": ICP_FINTECH_ID},
            {"name": "Klarna", "domain": "klarna.com", "headcount": 5000, "industry": "Fintech", "score": 78, "reason": "Active intent in financing sector, headcount matches.", "icp": ICP_FINTECH_ID},
        ]

        accounts_map = {}
        for idx, acct in enumerate(accounts_data):
            # Check if exists
            res = await session.execute(
                text("SELECT id FROM accounts WHERE tenant_id = :tid AND domain = :dom"),
                {"tid": TENANT_ID, "dom": acct["domain"]}
            )
            acct_row = res.first()
            if not acct_row:
                account = Account(
                    id=uuid.uuid4(),
                    tenant_id=TENANT_ID,
                    name=acct["name"],
                    domain=acct["domain"],
                    headcount=acct["headcount"],
                    industry=acct["industry"],
                    icp_id=acct["icp"],
                    icp_score=float(acct["score"]),
                    icp_score_reason=acct["reason"],
                    stage=AccountStage.prospect,
                    technologies=["React", "AWS", "PostgreSQL"] if acct["icp"] == ICP_SAAS_ID else ["Java", "Kubernetes", "PCI-DSS"],
                    enriched_at=datetime.utcnow() - timedelta(days=2),
                    enrichment_source="apollo"
                )
                session.add(account)
                await session.flush()
                accounts_map[acct["name"]] = account.id
                print(f"Seeded Account: {acct['name']}")
            else:
                accounts_map[acct["name"]] = acct_row[0]

        # 5. Contacts (25 Contacts)
        contacts_data = [
            # Stripe
            {"first": "Patrick", "last": "Collison", "email": "p.collison@stripe.com", "title": "CTO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Stripe"},
            {"first": "John", "last": "Collison", "email": "john.c@stripe.com", "title": "VP Engineering", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Stripe"},
            
            # Slack
            {"first": "Stewart", "last": "Butterfield", "email": "stewart@slack.com", "title": "CTO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Slack"},
            {"first": "Cal", "last": "Henderson", "email": "cal@slack.com", "title": "VP of Infrastructure", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Slack"},
            {"first": "Kate", "last": "Grooms", "email": "kate.g@slack.com", "title": "Director of Engineering", "seniority": ContactSeniority.director, "dept": ContactDepartment.engineering, "acct": "Slack"},

            # Zoom
            {"first": "Eric", "last": "Yuan", "email": "eric@zoom.us", "title": "CTO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Zoom"},
            {"first": "Yusuf", "last": "Kazi", "email": "yusuf.k@zoom.us", "title": "Head of Engineering", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Zoom"},

            # HubSpot
            {"first": "Dharmesh", "last": "Shah", "email": "dshah@hubspot.com", "title": "CTO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "HubSpot"},
            {"first": "Brian", "last": "Halligan", "email": "bhalligan@hubspot.com", "title": "Director of Product Engineering", "seniority": ContactSeniority.director, "dept": ContactDepartment.engineering, "acct": "HubSpot"},

            # Retool
            {"first": "David", "last": "Hsu", "email": "david@retool.com", "title": "CTO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Retool"},
            {"first": "Sean", "last": "Albert", "email": "sean@retool.com", "title": "Director of Security", "seniority": ContactSeniority.director, "dept": ContactDepartment.engineering, "acct": "Retool"},

            # Figma
            {"first": "Dylan", "last": "Field", "email": "dylan@figma.com", "title": "CTO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Figma"},
            {"first": "Sho", "last": "Kuwamoto", "email": "sho@figma.com", "title": "VP Engineering", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Figma"},
            {"first": "Kris", "last": "Rasmussen", "email": "kris@figma.com", "title": "Director of Infrastructure", "seniority": ContactSeniority.director, "dept": ContactDepartment.engineering, "acct": "Figma"},

            # Vercel
            {"first": "Guillermo", "last": "Rauch", "email": "rauchg@vercel.com", "title": "CTO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Vercel"},
            {"first": "Lee", "last": "Robinson", "email": "lee@vercel.com", "title": "Head of Engineering", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Vercel"},

            # Revolut
            {"first": "Nikolay", "last": "Storonsky", "email": "nik@revolut.com", "title": "CISO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Revolut"},
            {"first": "Vlad", "last": "Yatsenko", "email": "vlad@revolut.com", "title": "VP of Security", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Revolut"},
            
            # Plaid
            {"first": "Zach", "last": "Perret", "email": "zach@plaid.com", "title": "CISO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Plaid"},
            {"first": "Jean-Denis", "last": "Greze", "email": "jdg@plaid.com", "title": "Head of Infrastructure", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Plaid"},

            # Adyen
            {"first": "Pieter", "last": "van der Does", "email": "pieter@adyen.com", "title": "CISO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Adyen"},

            # Robinhood
            {"first": "Vlad", "last": "Tenev", "email": "vlad@robinhood.com", "title": "CISO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Robinhood"},
            {"first": "Baiju", "last": "Bhatt", "email": "baiju@robinhood.com", "title": "VP of Security Infrastructure", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Robinhood"},

            # Klarna
            {"first": "Sebastian", "last": "Siemiatkowski", "email": "seb@klarna.com", "title": "CISO", "seniority": ContactSeniority.cxo, "dept": ContactDepartment.engineering, "acct": "Klarna"},
            {"first": "Koen", "last": "Koppen", "email": "koen@klarna.com", "title": "Head of Enterprise Security", "seniority": ContactSeniority.vp, "dept": ContactDepartment.engineering, "acct": "Klarna"},
        ]

        for con in contacts_data:
            res = await session.execute(
                text("SELECT id FROM contacts WHERE tenant_id = :tid AND email = :em"),
                {"tid": TENANT_ID, "em": con["email"]}
            )
            con_row = res.first()
            if not con_row and con["acct"] in accounts_map:
                contact = Contact(
                    id=uuid.uuid4(),
                    tenant_id=TENANT_ID,
                    account_id=accounts_map[con["acct"]],
                    first_name=con["first"],
                    last_name=con["last"],
                    email=con["email"],
                    title=con["title"],
                    seniority=con["seniority"],
                    department=con["dept"],
                    linkedin_url=f"https://linkedin.com/in/{con['first'].lower()}-{con['last'].lower()}",
                    enriched=True,
                    enriched_at=datetime.utcnow() - timedelta(days=2),
                    enrichment_source="apollo",
                    persona_match={"matched": True, "reason": "Target engineering leadership persona"}
                )
                session.add(contact)
                print(f"Seeded Contact: {con['first']} {con['last']} at {con['acct']}")

        # 6. Signals (15 Signals)
        signals_data = [
            {"type": SignalType.job_posting, "source": "LinkedIn", "strength": 0.85, "acct": "Stripe", "summary": "Hiring a Senior React Engineer for checkout services."},
            {"type": SignalType.tech_install, "source": "BuiltWith", "strength": 0.90, "acct": "Stripe", "summary": "Installed AWS CloudTrail & Kubernetes security monitors."},
            {"type": SignalType.web_visit, "source": "Clearbit", "strength": 0.65, "acct": "Slack", "summary": "5 engineering visitors on pricing page in past 24h."},
            {"type": SignalType.job_posting, "source": "Indeed", "strength": 0.80, "acct": "Slack", "summary": "Hiring VP of Infrastructure with focus on SOC2 compliance."},
            {"type": SignalType.news, "source": "TechCrunch", "strength": 0.95, "acct": "Retool", "summary": "Retool raises $75M in Series C to fund enterprise security products."},
            {"type": SignalType.funding, "source": "Crunchbase", "strength": 0.90, "acct": "Figma", "summary": "Figma secured strategic venture injection to expand infrastructure."},
            {"type": SignalType.web_visit, "source": "G2", "strength": 0.75, "acct": "Vercel", "summary": "Vercel employees researching enterprise deployment firewalls."},
            {"type": SignalType.job_posting, "source": "LinkedIn", "strength": 0.70, "acct": "Revolut", "summary": "Hiring CISO operations lead in London office."},
            {"type": SignalType.funding, "source": "TechCrunch", "strength": 0.85, "acct": "Revolut", "summary": "Revolut secures new licensing terms with significant asset backing."},
            {"type": SignalType.tech_install, "source": "BuiltWith", "strength": 0.95, "acct": "Plaid", "summary": "Detected integration of enterprise compliance validator."},
            {"type": SignalType.job_posting, "source": "Indeed", "strength": 0.80, "acct": "Adyen", "summary": "Hiring multiple PCI-DSS compliance controllers."},
            {"type": SignalType.web_visit, "source": "Clearbit", "strength": 0.60, "acct": "Robinhood", "summary": "Multiple high-frequency page visits from Robinhood HQ subnets."},
            {"type": SignalType.funding, "source": "Crunchbase", "strength": 0.85, "acct": "Robinhood", "summary": " Robinhood increases lines of credit for operations by $500M."},
            {"type": SignalType.job_posting, "source": "LinkedIn", "strength": 0.75, "acct": "Klarna", "summary": "Hiring enterprise threat modeller in Stockholm."},
            {"type": SignalType.news, "source": "Bloomberg", "strength": 0.70, "acct": "Klarna", "summary": "Klarna expands financial operations in North America with strict SEC compliance."},
        ]

        for sig in signals_data:
            if sig["acct"] in accounts_map:
                res = await session.execute(
                    text("SELECT id FROM signals WHERE tenant_id = :tid AND account_id = :aid AND summary = :sum"),
                    {"tid": TENANT_ID, "aid": accounts_map[sig["acct"]], "sum": sig["summary"]}
                )
                if not res.first():
                    signal = Signal(
                        id=uuid.uuid4(),
                        tenant_id=TENANT_ID,
                        account_id=accounts_map[sig["acct"]],
                        signal_type=sig["type"],
                        source=sig["source"],
                        strength=sig["strength"],
                        summary=sig["summary"],
                        raw_data={"crawled_at": datetime.utcnow().isoformat()},
                        captured_at=datetime.utcnow() - timedelta(days=1)
                    )
                    session.add(signal)
                    print(f"Seeded Signal: {sig['type']} for {sig['acct']}")

        # 7. Agent Traces (3 Completed runs)
        trace_runs = [
            {
                "id": uuid.UUID("3c4d5e6f-7a8b-9c0d-1e2f-3a4b5c6d7e8f"),
                "agent": "Prospect Loop",
                "status": TraceStatus.completed,
                "input": {"icp_id": str(ICP_SAAS_ID)},
                "tokens": 4500,
                "cost": 0.0675,
                "steps": [
                    {"step_number": 1, "agent": "icp_matcher", "reasoning": "Matching Mid-market SaaS ICP parameters...", "tool_name": "search_accounts_apollo", "tool_input": {"headcount_min": 50}, "tool_output": {"saved_accounts": 3}, "timestamp": (datetime.utcnow() - timedelta(hours=2)).isoformat(), "tokens_used": 1200},
                    {"step_number": 2, "agent": "enricher", "reasoning": "Searching contacts for decision-makers in Stripe and Slack...", "tool_name": "enrich_contact_apollo", "tool_input": {"domain": "stripe.com"}, "tool_output": {"contacts_saved": 2}, "timestamp": (datetime.utcnow() - timedelta(hours=1, minutes=50)).isoformat(), "tokens_used": 1500},
                    {"step_number": 3, "agent": "signal_analyst", "reasoning": "Analyzing hiring trends and web visit metrics...", "tool_name": "get_intent_signals_apollo", "tool_input": {"domain": "stripe.com"}, "tool_output": {"signals_captured": 2}, "timestamp": (datetime.utcnow() - timedelta(hours=1, minutes=45)).isoformat(), "tokens_used": 800},
                    {"step_number": 4, "agent": "outreach_writer", "reasoning": "Writing hyper-personalized outreach draft to Patrick Collison...", "tool_name": "save_outreach_draft", "tool_input": {"contact": "Patrick Collison"}, "tool_output": {"status": "saved", "draft_id": str(uuid.uuid4())}, "timestamp": (datetime.utcnow() - timedelta(hours=1, minutes=40)).isoformat(), "tokens_used": 1000}
                ]
            },
            {
                "id": uuid.UUID("9c8b7a6f-5e4d-3c2b-1a0f-9e8d7c6b5a4f"),
                "agent": "Prospect Loop",
                "status": TraceStatus.completed,
                "input": {"icp_id": str(ICP_SAAS_ID)},
                "tokens": 5800,
                "cost": 0.087,
                "steps": [
                    {"step_number": 1, "agent": "icp_matcher", "reasoning": "Searching for high-priority SaaS targets...", "tool_name": "search_accounts_apollo", "tool_input": {"technologies": ["React"]}, "tool_output": {"saved_accounts": 2}, "timestamp": (datetime.utcnow() - timedelta(hours=4)).isoformat(), "tokens_used": 1500},
                    {"step_number": 2, "agent": "enricher", "reasoning": "Enriching VP of Engineering at Retool...", "tool_name": "enrich_contact_apollo", "tool_input": {"domain": "retool.com"}, "tool_output": {"contacts_saved": 1}, "timestamp": (datetime.utcnow() - timedelta(hours=3, minutes=50)).isoformat(), "tokens_used": 1800},
                    {"step_number": 3, "agent": "signal_analyst", "reasoning": "Ingesting recent tech stack signals...", "tool_name": "get_intent_signals_apollo", "tool_input": {"domain": "retool.com"}, "tool_output": {"signals_captured": 1}, "timestamp": (datetime.utcnow() - timedelta(hours=3, minutes=40)).isoformat(), "tokens_used": 1000},
                    {"step_number": 4, "agent": "outreach_writer", "reasoning": "Formulating security infrastructure pitch for Retool Director...", "tool_name": "save_outreach_draft", "tool_input": {"contact": "David Hsu"}, "tool_output": {"status": "saved", "draft_id": str(uuid.uuid4())}, "timestamp": (datetime.utcnow() - timedelta(hours=3, minutes=30)).isoformat(), "tokens_used": 1500}
                ]
            },
            {
                "id": uuid.UUID("a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d"),
                "agent": "Prospect Loop",
                "status": TraceStatus.completed,
                "input": {"icp_id": str(ICP_FINTECH_ID)},
                "tokens": 7100,
                "cost": 0.1065,
                "steps": [
                    {"step_number": 1, "agent": "icp_matcher", "reasoning": "Matching Enterprise FinTech target profiles with 1000+ staff...", "tool_name": "search_accounts_apollo", "tool_input": {"headcount_min": 1000}, "tool_output": {"saved_accounts": 2}, "timestamp": (datetime.utcnow() - timedelta(hours=8)).isoformat(), "tokens_used": 2000},
                    {"step_number": 2, "agent": "enricher", "reasoning": "Enriching CISOs for Plaid and Revolut...", "tool_name": "enrich_contact_apollo", "tool_input": {"domain": "plaid.com"}, "tool_output": {"contacts_saved": 2}, "timestamp": (datetime.utcnow() - timedelta(hours=7, minutes=40)).isoformat(), "tokens_used": 2100},
                    {"step_number": 3, "agent": "signal_analyst", "reasoning": "Retrieving PCI compliance hiring indicators...", "tool_name": "get_intent_signals_apollo", "tool_input": {"domain": "plaid.com"}, "tool_output": {"signals_captured": 2}, "timestamp": (datetime.utcnow() - timedelta(hours=7, minutes=30)).isoformat(), "tokens_used": 1200},
                    {"step_number": 4, "agent": "outreach_writer", "reasoning": "Creating tailored security compliance pitch draft...", "tool_name": "save_outreach_draft", "tool_input": {"contact": "Zach Perret"}, "tool_output": {"status": "saved", "draft_id": str(uuid.uuid4())}, "timestamp": (datetime.utcnow() - timedelta(hours=7, minutes=20)).isoformat(), "tokens_used": 1800}
                ]
            }
        ]

        for tr in trace_runs:
            res = await session.execute(
                text("SELECT id FROM agent_traces WHERE tenant_id = :tid AND run_id = :rid"),
                {"tid": TENANT_ID, "rid": tr["id"]}
            )
            if not res.first():
                trace = AgentTrace(
                    id=uuid.uuid4(),
                    tenant_id=TENANT_ID,
                    agent_name=tr["agent"],
                    run_id=tr["id"],
                    trigger_input=tr["input"],
                    steps=tr["steps"],
                    final_output={"drafts_generated": 1, "completed_at": datetime.utcnow().isoformat()},
                    status=tr["status"],
                    total_tokens=tr["tokens"],
                    total_cost_usd=tr["cost"],
                    latency_ms=15200,
                    created_at=datetime.utcnow() - timedelta(hours=1)
                )
                session.add(trace)
                print(f"Seeded AgentTrace: {tr['id']}")

        await session.commit()
        print("Database seeding completed successfully!")

if __name__ == "__main__":
    asyncio.run(seed_data())
