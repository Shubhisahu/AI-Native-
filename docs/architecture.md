# Architecture Blueprint — AI-Native GTM Platform

This document describes the foundational architectural decisions behind the AI-Native GTM Platform backbone.

---

## 1. State Machine Orchestration: Why LangGraph?

Instead of linear LLM chains (which execute sequentially without cycles), we employ **LangGraph** to model our Prospecting loop as a stateful, cyclic Directed Acyclic Graph (DAG) state machine:

```mermaid
graph TD
    Start([Start]) --> matcher[icp_matcher]
    matcher --> enricher[enricher]
    enricher --> analyst[signal_analyst]
    analyst --> writer[outreach_writer]
    writer --> review_gate{Needs Review?}
    review_gate -- Yes --> gate[human_review_gate]
    review_gate -- No --> End([End])
    gate --> End
```

### Key Advantages of LangGraph over Simple Chains:
1. **State Persistence**: The unified `ProspectState` TypedDict holds intermediate results (found accounts, enriched contacts, generated drafts) and errors.
2. **Conditional Branching**: The `outreach_writer` node evaluates its own confidence. If it falls below $0.7$ (or targets high-priority accounts), the graph dynamically redirects execution to a `human_review_gate` instead of ending immediately.
3. **Fault Tolerance & Retries**: Because nodes are decoupled and stateful, failed nodes can easily back off, execute retry mechanisms, or resume from checkpoints.
4. **Human-in-the-loop (HITL) Gateways**: Supports intermediate manual review. In a production deployment, the graph can freeze state at the review node, wait for a webhook from the UI, and resume once edited/approved.

---

## 2. Source of Truth: Why PostgreSQL over a Vector DB?

While vector databases (e.g. Pinecone) are excellent for high-dimensional semantic search, a professional enterprise GTM pipeline requires a relational database as its core engine:

1. **Structured GTM Relationships**: Deals, companies, activities, and contacts are deeply relational. PostgreSQL maintains structural referential integrity (foreign keys, cascading deletes, transactions) that vector stores lack.
2. **Row-Level Security (RLS)**: PostgreSQL native RLS guarantees absolute tenant isolation at the database engine layer.
3. **JSONB Hybrid Model**: By utilizing `JSONB` columns with **GIN indexes**, we store raw third-party signals, dynamic agent steps, and custom attributes with Mongo-like schema flexibility, while retaining SQL consistency.
4. **Vector Search via `pgvector`**: If semantic matching on company profiles is required, the `pgvector` extension can be enabled in PostgreSQL directly. This keeps our architectural stack lean.

---

## 3. Integration Framework & Adapter Registry

To prevent third-party API quirks from polluting core agent logic, we utilize an **Adapter Registry Pattern** combined with a symmetric encryption credential manager.

```
       +---------------------------------------------+
       |             LangGraph Agents                |
       +---------------------------------------------+
                              |
                     (Calls db_tools &
                      external_tools)
                              v
       +---------------------------------------------+
       |            OAuth Manager & Registry         |
       +---------------------------------------------+
                              |
                 (Resolves Credential / Key,
                  Decrypts AES Fernet Key)
                              v
       +---------------------------------------------+
       |             Apollo.io Adapter               |
       |  (Real httpx requests / Rate limit backoff) |
       +---------------------------------------------+
```

### Decoupled Extension Interface:
* Downstream agents call high-level wrappers like `search_accounts_apollo()`.
* The registry maps the `"apollo"` token to the active class. Adding a second integration (like a Clearbit profile scraper) is accomplished by subclassing `IntegrationBase` and adding one line to `REGISTRY` in `registry.py` without rewriting any core orchestration.
* Credentials are encrypted at rest using `cryptography.fernet` symmetric AES keys loaded from environment variables, protecting sensitive client secrets.

---

## 4. Platform Expansion: Engage, Manage, and Operate

This backbone serves as the common denominator for subsequent operations:

* **Engage**: Would register new graph pipelines (e.g. `SequenceGraph`) that consume approved outreach drafts from `Activity` table, dispatch them via SMTP/SendGrid, and crawl calendar invites to log meeting activities.
* **Manage**: Plugs in an Opportunity tracker, using relational maps between Contacts and Accounts to forecast ARR and log pipeline transitions in the `opportunities` table.
* **Operate**: Exposes tenant analytics and runs cron triggers using our background scheduler to verify credential health and signal decay indices.

---

## 5. Deliberately Deferred Items (Production Gap Analysis)

For the initial release, specific features have been stubbed to focus on agent completeness:
1. **SMTP Mail Sending**: Approving a draft in `outreach.py` logs a sent email activity event but does not connect to an active SMTP mailer server.
2. **Interactive OAuth 2.0 Web Flows**: Authenticators rely on secure API keys. The OAuth refresh hook in `oauth_manager.py` is fully functional but expects credentials to be seeded or connected via API.
3. **Calendar Synchronizers**: Booking meetings is modeled as a logged Activity but does not communicate with external Google Workspace/Outlook endpoints.
