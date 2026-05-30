# AI-Native GTM Platform Backbone 🚀

An enterprise-ready, multi-tenant B2B Go-To-Market (GTM) orchestrator where AI agents are first-class actors doing real multi-step work. The platform leverages a stateful **LangGraph** DAG pipeline that automatically searches organizations, scores matches against Ideal Customer Profiles (ICPs) using structured LLM outputs (**GPT-4o**), discovers and enriches decision-maker contacts via a production-grade **Apollo.io API**, normalizes buyer intent signals, and writes hyper-personalized cold outreach email campaigns. The database layer (**PostgreSQL** via SQLAlchemy 2.0 & Alembic) enforces strict multi-tenancy isolation using native **Row-Level Security (RLS)**, making the entire platform robust, secure, and easily extensible.

---

## 🛠️ Quick Start & Setup

To boot the complete platform (PostgreSQL database, FastAPI API server, and React frontend) from a fresh clone:

### Step 1: Copy Environment Variables
Copy the environment variables template to `.env`:
```bash
cp .env.example .env
```

### Step 2: Fill Environment Variables
Open `.env` and configure the 4 required variables:
1. `POSTGRES_PASSWORD`: Any secure string.
2. `OPENAI_API_KEY`: Your OpenAI API key (from platform.openai.com).
3. `APOLLO_API_KEY`: Your Apollo API key (from app.apollo.io -> Settings -> API Keys).
4. `ENCRYPTION_KEY`: A secure symmetric key. Generate it by running:
   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

### Step 3: Launch Services via Docker Compose
Build and start the complete container stack:
```bash
docker compose -f infra/docker-compose.yml up --build
```
*Note: Once database is healthy, the backend container automatically starts, runs Alembic migrations, enables RLS policies, and inserts all high-fidelity GTM seed data.*

---

## 🔍 Reviewer Checklist: How to Run the Prospect Loop

To verify the platform's features, follow this walkthrough:

1. **Access the Dashboard UI**:
   * Open your browser and navigate to `http://localhost:3000`.
   * You will be greeted by the premium obsidian dashboard interface.

2. **Define or Choose an ICP**:
   * In the sidebar menu, click **ICP Builder**.
   * Under *Profile Templates* on the left, select the seeded **Mid-market SaaS** or **Enterprise FinTech** profile.
   * Review its target headcount range, industries, job titles, and intent triggers. You can modify any parameters or add custom persona titles.

3. **Trigger the Prospecting Loop**:
   * Click the glowing **Trigger Prospecting Loop** button.
   * The UI will instantly dispatch a background task to the FastAPI backend and redirect you to the **Agent Telemetry** view.

4. **Monitor Live Agent Traces**:
   * Inspect the vertical timeline updating in real-time.
   * Review step-by-step agent reasoning, tool inputs/outputs, token costs, and elapsed latencies.
   * Confirm **icp_matcher** scored discovered companies, **enricher** found contacts, **signal_analyst** normalized job postings, and **outreach_writer** drafted cold emails.

5. **Perform Human-in-the-loop Review**:
   * Click **Outreach Review** in the sidebar.
   * You will see the drafts queue awaiting approval.
   * Edit a subject line or email body inline, click **Save Changes**, then click **Approve & Send** or **Reject Draft** to witness smooth queue-clearing micro-animations.

---

## 🗺️ Repository Structure

```
/
├── backbone/                  # API, database models, and agent orchestration
│   ├── db/
│   │   ├── database.py        # SQLAlchemy async engine & RLS injection
│   │   ├── models.py          # SQLAlchemy 2.0 ORM models
│   │   ├── migrations/        # Alembic initial migrations & RLS policies
│   │   └── seed.py            # High-fidelity B2B seed data seeder
│   ├── agents/
│   │   ├── orchestrator.py    # Stateful LangGraph definition
│   │   ├── icp_matcher.py     # ICP matching agent node
│   │   ├── enricher.py        # Contact enrichment agent node
│   │   ├── signal_analyst.py  # Intent signal agent node
│   │   ├── outreach_writer.py # Outreach generation agent node
│   │   └── tools/
│   │       ├── db_tools.py    # Multi-tenant DB tool helpers
│   │       └── external_tools.py # Adapter integration tool helpers
│   ├── integrations/
│   │   ├── base.py            # IntegrationBase abstract class
│   │   ├── registry.py        # Integration adapter registry
│   │   ├── apollo.py          # Apollo.io adapter (real REST implementation)
│   │   └── oauth_manager.py   # Token storage, AES Fernet encryption
│   └── api/
│       ├── main.py            # FastAPI app entry point & startup hooks
│       ├── middleware/
│       │   └── tenant.py      # Tenant X-Tenant-ID context middleware
│       └── routers/           # Accounts, Contacts, Signals, Prospect, etc.
├── prospect/                  # React Frontend client application
│   ├── src/
│   │   ├── App.tsx            # Main shell & router bindings
│   │   ├── index.css          # Premium Obsidian CSS design system
│   │   ├── pages/             # Dashboard, Grids, Review Stack, timelines
│   │   └── api/
│   │       └── client.ts      # API client injecting X-Tenant-ID
│   ├── package.json
│   └── vite.config.ts
├── infra/                     # Infrastructure packaging configurations
│   ├── docker-compose.yml
│   ├── Dockerfile.backend
│   └── Dockerfile.frontend
├── docs/                      # Technical blueprints and guidelines
│   ├── architecture.md
│   ├── agents.md
│   └── integrations.md
├── traces/                    # Historical telemetry trace logs
│   ├── trace_001.md
│   ├── trace_002.md
│   └── trace_003.md
├── tests/                     # Security and GTM verification test suite
│   ├── test_prospect_loop.py
│   ├── test_agents.py
│   └── test_multitenancy.py
├── requirements.txt           # Python backend dependencies
└── README.md
```

---

## ⚖️ Capability Matrix: What's Built vs. Stubbed

| Category | Component / Capability | Status | Specific Technical Details |
| :--- | :--- | :--- | :--- |
| **Data Layer** | Multi-Tenancy (RLS) | **BUILT** | PostgreSQL Row Level Security enabled on all GTM tables. `app.current_tenant_id` session parameters dynamically set in dependency handlers. |
| **Data Layer** | Extensible Schemas | **BUILT** | Accounts and Contacts tables include `custom_fields: JSONB` columns backed by **GIN indexes** for sub-millisecond custom query speeds. |
| **Integrations** | Apollo API Adapter | **BUILT** | Fully integrated with Apollo `/organizations/search` and `/mixed_people/search` REST endpoints. Features async 429 rate limit backoff. |
| **Integrations** | Credentials Security | **BUILT** | Access tokens are encrypted/decrypted symmetrically at rest using standard **AES Fernet** cryptography. |
| **Agent Layer** | Stateful DAG Graph | **BUILT** | Complete **LangGraph** orchestrator directing execution from matchers to enrichers, analysts, writers, and HITL gate check blocks. |
| **Agent Layer** | Telemetry Traces | **BUILT** | Intermediate reasoning, inputs, outputs, token consumption, and cost calculations are logged in real-time to the database. |
| **API Layer** | FastAPI Web Server | **BUILT** | Registers CORS, executes pipeline tasks asynchronously, and mounts isolated router groups. |
| **Frontend** | Obsidian Dark UI | **BUILT** | Premium dashboard custom-built with vanilla HSL variables, fluid layouts, sliders, drawer modals, and step-telemetry timeline cards. |
| **Delivery** | Email Sending | *STUBBED* | Approving outreach drafts logs `ActivityType.email_sent` history items but does not establish active SMTP connections. |
| **Delivery** | Google Calendar Sync | *STUBBED* | Booking meetings is logged in the CRM database but does not communicate with external calendar servers. |
