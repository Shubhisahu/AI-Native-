// API Client for AI-Native GTM Platform Backbone

// Seed Tenant ID is stored as the default active context
export const SEED_TENANT_ID = "e98f0290-781a-464a-bd5c-ee7a8927dc00";

export const getActiveTenantId = (): string => {
  const tid = localStorage.getItem("gtm_active_tenant_id");
  if (!tid) {
    localStorage.setItem("gtm_active_tenant_id", SEED_TENANT_ID);
    return SEED_TENANT_ID;
  }
  return tid;
};

export const setActiveTenantId = (tenantId: string) => {
  localStorage.setItem("gtm_active_tenant_id", tenantId);
  window.dispatchEvent(new Event("tenantChanged"));
};

const getHeaders = () => {
  return {
    "Content-Type": "application/json",
    "X-Tenant-ID": getActiveTenantId()
  };
};

const BASE_URL = "/api/v1";

export const apiClient = {
  // --- Accounts ---
  async getAccounts(stage?: string, minScore?: number): Promise<any[]> {
    let url = `${BASE_URL}/accounts`;
    const params = new URLSearchParams();
    if (stage) params.append("stage", stage);
    if (minScore !== undefined) params.append("min_score", minScore.toString());
    
    if (params.toString()) {
      url += `?${params.toString()}`;
    }
    
    const res = await fetch(url, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async getAccount(id: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/accounts/${id}`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async updateAccount(id: string, payload: { stage?: string; custom_fields?: any }): Promise<any> {
    const res = await fetch(`${BASE_URL}/accounts/${id}`, {
      method: "PATCH",
      headers: getHeaders(),
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  // --- Contacts ---
  async getContacts(accountId?: string): Promise<any[]> {
    let url = `${BASE_URL}/contacts`;
    if (accountId) {
      url += `?account_id=${accountId}`;
    }
    const res = await fetch(url, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async updateContact(id: string, payload: any): Promise<any> {
    const res = await fetch(`${BASE_URL}/contacts/${id}`, {
      method: "PATCH",
      headers: getHeaders(),
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  // --- Signals ---
  async getSignals(accountId?: string, type?: string): Promise<any[]> {
    let url = `${BASE_URL}/signals`;
    const params = new URLSearchParams();
    if (accountId) params.append("account_id", accountId);
    if (type) params.append("signal_type", type);
    
    if (params.toString()) {
      url += `?${params.toString()}`;
    }
    
    const res = await fetch(url, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  // --- ICPs ---
  async getICPs(): Promise<any[]> {
    const res = await fetch(`${BASE_URL}/icps`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async createICP(payload: { name: string; description?: string; firmographics?: any; persona_titles?: string[]; intent_signals?: any[] }): Promise<any> {
    const res = await fetch(`${BASE_URL}/icps`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  // --- Prospect Runs ---
  async triggerProspectRun(icpId: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/prospect/run`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ icp_id: icpId })
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async getProspectRuns(): Promise<any[]> {
    const res = await fetch(`${BASE_URL}/prospect/runs`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async getProspectRun(runId: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/prospect/runs/${runId}`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  // --- Outreach Review ---
  async getOutreachDrafts(): Promise<any[]> {
    const res = await fetch(`${BASE_URL}/outreach`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async approveDraft(id: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/outreach/${id}/approve`, {
      method: "PATCH",
      headers: getHeaders()
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async editDraft(id: string, payload: { subject?: string; body?: string }): Promise<any> {
    const res = await fetch(`${BASE_URL}/outreach/${id}/edit`, {
      method: "PATCH",
      headers: getHeaders(),
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async rejectDraft(id: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/outreach/${id}`, {
      method: "DELETE",
      headers: getHeaders()
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  // --- Integrations ---
  async getIntegrations(): Promise<any[]> {
    const res = await fetch(`${BASE_URL}/integrations`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async connectIntegration(provider: string, apiKey: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/integrations/connect`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ provider, api_key: apiKey })
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async disconnectIntegration(provider: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/integrations/${provider}`, {
      method: "DELETE",
      headers: getHeaders()
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  // --- Traces ---
  async getTraces(): Promise<any[]> {
    const res = await fetch(`${BASE_URL}/traces`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  async getTrace(id: string): Promise<any> {
    const res = await fetch(`${BASE_URL}/traces/${id}`, { headers: getHeaders() });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  }
};
