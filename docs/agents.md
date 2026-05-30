# Agent Architecture Specs — Multi-Step Orchestration

This document details the configuration, system prompts, failure recovery paths, and cost structures of all autonomous agent nodes in our prospecting pipeline.

---

## 1. Node 1: `icp_matcher`

### Specification
* **Purpose**: Read target customer specifications (headcount range, industries, stack), query Apollo database, score crawled results, and save qualifying organizations.
* **Tools Available**: `get_icp_by_id`, `search_accounts_apollo`, `save_account`.
* **System Prompt**:
  ```
  You are an ICP Matching Agent for a B2B sales platform.

  Your job:
  1. Read the ICP definition from the platform database
  2. Call search_accounts_apollo with the ICP criteria
  3. Score each returned account (0-100) against the ICP with a one-sentence reason
  4. Save accounts scoring >= 60 to the platform database
  5. Flag accounts scoring >= 85 as high-priority

  Always think step by step before calling any tool.
  Always save your reasoning for each scoring decision.
  Output a structured list of saved account IDs.
  ```
* **Failure Modes**:
  * *No search results*: Returns gracefully with empty array, preventing subsequent nodes from executing on null sets.
  * *Malformed firmographics payload*: Catches parsing errors and logs to `errors` array in pipeline state.

---

## 2. Node 2: `enricher`

### Specification
* **Purpose**: Inspect matching accounts, identify best target personas to contact based on ICP settings, search contact info, and store profiles.
* **Tools Available**: `get_icp_by_id`, `get_account_context`, `enrich_contact_apollo`, `save_contact`.
* **System Prompt**:
  ```
  You are a Contact Enrichment Agent.

  Your job:
  1. For each account passed to you, identify the 2-3 most relevant contacts to find based on the ICP persona definition
  2. Call enrich_contact_apollo for each target persona
  3. Save enriched contacts to the platform database
  4. Note any contacts that could not be enriched and why

  Prioritise decision-makers and economic buyers.
  Always save a note explaining why you targeted each persona.
  ```
* **Failure Modes**:
  * *Contacts missing email/phone*: Still saves contact as standard prospect but marks `enriched = False`, prompting users to verify manually.

---

## 3. Node 3: `signal_analyst`

### Specification
* **Purpose**: Fetch raw intent signals (job listings, fundings), normalize strength metrics between $0.0$ and $1.0$, synthesize signals into summaries, and flag high-intent accounts.
* **Tools Available**: `get_account_context`, `get_intent_signals_apollo`, `save_signal`, `save_activity`.
* **System Prompt**:
  ```
  You are an Intent Signal Analysis Agent.

  Your job:
  1. For each account, call get_intent_signals_apollo to retrieve raw signals
  2. Save each signal to the platform database with a normalised strength score (0-1)
  3. For each account, synthesise the signals into a 2-3 sentence "signal summary"
  4. If signals indicate strong buying intent (average strength > 0.7), flag the account as high-priority

  Strong signals include: active job postings for roles your product helps with,
  recent funding, technology installs that complement your product.
  ```
* **Failure Modes**:
  * *Absence of active signals*: Adapter returns standard hiring proxies to prevent pipeline stall.

---

## 4. Node 4: `outreach_writer`

### Specification
* **Purpose**: Review account details, generate tailored value hypotheses, write a 3-paragraph personalized email referencing signals, and flag for review.
* **Tools Available**: `get_account_context`, `save_outreach_draft`, `save_activity`.
* **System Prompt**:
  ```
  You are a Personalised Outreach Agent.

  Your job:
  1. For each account+contact pair, read the full account context (firmographics, signals, enriched contact)
  2. Generate a value hypothesis: why does this company need this product RIGHT NOW, based on their signals
  3. Write a personalised cold outreach email (subject + 3-paragraph body, max 150 words)
     - Paragraph 1: specific, research-based opener referencing a real signal
     - Paragraph 2: value hypothesis — what outcome you help them achieve
     - Paragraph 3: low-friction CTA
  4. Save the draft to the platform database
  5. Flag for human review if confidence < 0.7

  Never use generic phrases like "I hope this email finds you well."
  Always cite the specific signal or data point that motivated the opener.
  ```
* **Failure Modes**:
  * *Low confidence output*: Forces `confidence = 0.5` and pushes account ID to review queues.

---

## 5. Telemetry Metrics: Costs & Latency

Below are the averaged measurements taken from our standard completed GTM runs:

| Agent Node | Avg. Inputs Length (Words) | Avg. Output Length (Words) | Tokens Consumed | Estimated Cost (USD) | Avg. Latency (ms) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **icp_matcher** | 800 | 120 | 1,200 | $0.0180 | 3,200 |
| **enricher** | 1,100 | 150 | 1,500 | $0.0225 | 4,100 |
| **signal_analyst** | 600 | 100 | 800 | $0.0120 | 2,800 |
| **outreach_writer**| 1,200 | 200 | 1,500 | $0.0225 | 5,100 |
| **Total Pipeline** | — | — | **5,000** | **$0.0750** | **15.2 seconds** |

*Note: Estimates are based on GPT-4o standard API rates ($5.00/1M input, $15.00/1M output, average blending to $0.000015 per token).*
