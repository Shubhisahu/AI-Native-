# Integrations Guide — Apollo.io & Custom Adapters

This document details our Apollo.io adapter implementation and provides a step-by-step tutorial on extending the GTM platform with a second data provider (e.g., Clearbit).

---

## 1. Apollo.io Adapter Specifications

We connect to Apollo's production APIs to automate account search and contact enrichment:

### A. Endpoints & Payloads
1. **Organization Discovery (`/organizations/search`)**:
   * Method: `POST`
   * Target URL: `https://api.apollo.io/v1/organizations/search`
   * Parameters: `organization_industries`, `organization_num_employees_ranges`, `organization_locations`, `page`, `per_page`.
   * Return: Normalizes nested company keys into a unified `Account` dictionary schema.
2. **Contact Identification & Enrichment (`/mixed_people/search`)**:
   * Method: `POST`
   * Target URL: `https://api.apollo.io/v1/mixed_people/search`
   * Parameters: `q_organization_domains`, `q_person_name`, `person_titles`, `page`.
   * Return: Normalizes person metadata, emails, phones, and LinkedIn URLs into a unified `Contact` dictionary schema.

### B. Rate Limit Guardrails
Apollo's free-tier rate limits API request rates. We implement exponential retry backoffs:
* **HTTP 429 Resilience**: Checks response status. If rate-limited, parses `x-rate-limit-reset-in-seconds` header, delays thread execution asynchronously, and re-submits the request.
* **HTTP 401 Expiration**: Immediately catches authorization failures, transitions the db `IntegrationCredential.status` to `error`/`expired`, and prompts users in the dashboard UI.
* **HTTP 5xx Recovery**: Applies exponential scaling delays (`2^attempt * 1s`) to network/server timeout exceptions, retrying up to 3 times before failing gracefully.

---

## 2. Step-by-Step Tutorial: How to Add Integration #2 (Clearbit)

Adding a new adapter is straightforward. It requires subclassing the base abstraction and registering the subclass. The orchestration nodes and FastAPI server are completely unaffected by the additions!

### Step 1: Create the Adapter Class
Create a new file `backbone/integrations/clearbit.py` and subclass `IntegrationBase`:

```python
# backbone/integrations/clearbit.py
import httpx
from backbone.integrations.base import IntegrationBase

class ClearbitIntegration(IntegrationBase):
    provider_name = "clearbit"
    auth_type = "api_key"
    base_url = "https://person.clearbit.com/v2"

    async def authenticate(self, credentials: dict) -> dict:
        # Validate Clearbit key via a ping check...
        return {"access_token": credentials["api_key"]}

    async def refresh_token(self, credential_record) -> dict:
        return {"access_token": credential_record.access_token_encrypted}

    async def test_connection(self, credential_record: dict) -> bool:
        # Check active status...
        return True

    async def search_accounts(self, icp: dict, limit: int = 25) -> list[dict]:
        # Connect to Clearbit Discovery API...
        return []

    async def enrich_contact(self, contact: dict) -> dict:
        # Query https://person.clearbit.com/v2/people/find given name/domain
        return {
            "first_name": "Sarah",
            "last_name": "Dev",
            "email": "sarah@domain.com",
            "title": "CTO",
            "enriched": True,
            "enrichment_source": "clearbit"
        }

    async def get_intent_signals(self, domain: str) -> list[dict]:
        # Connect to Clearbit Reveal / Signals endpoint...
        return []

    def transform_account(self, raw: dict) -> dict:
        return {
            "name": raw.get("company", {}).get("name"),
            "domain": raw.get("company", {}).get("domain"),
            "enrichment_source": "clearbit"
        }

    def transform_contact(self, raw: dict) -> dict:
        return {
            "first_name": raw.get("name", {}).get("givenName"),
            "last_name": raw.get("name", {}).get("familyName"),
            "email": raw.get("email"),
            "enrichment_source": "clearbit"
        }
```

### Step 2: Register the Adapter in the Registry
Open `backbone/integrations/registry.py` and add the import and mapping to the active `REGISTRY` dictionary:

```python
# backbone/integrations/registry.py
from backbone.integrations.base import IntegrationBase
from backbone.integrations.apollo import ApolloIntegration
from backbone.integrations.clearbit import ClearbitIntegration  # <-- Add import

REGISTRY: dict[str, type[IntegrationBase]] = {
    "apollo": ApolloIntegration,
    "clearbit": ClearbitIntegration,   # <-- Add active class mapping
}
```

### Done!
Clearbit is now a first-class citizen of our integrations layer. The DB seeder can save `provider="clearbit"` credentials, the OAuth manager will encrypt/decrypt and auto-refresh them, and downstream agents can call them simply by requesting `get_integration("clearbit")`.
