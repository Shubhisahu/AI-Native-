import React, { useState, useEffect } from "react";
import { 
  Building2, Globe, ArrowRight, UserCheck, ShieldAlert,
  Loader2, Star, Eye, Calendar, Mail, FileText, CheckCircle 
} from "lucide-react";
import { apiClient } from "../api/client.ts";

export default function AccountList() {
  const [accounts, setAccounts] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  
  // Filter states
  const [stageFilter, setStageFilter] = useState("");
  const [minScore, setMinScore] = useState(60);

  // Selected drawer state
  const [selectedAccountId, setSelectedAccountId] = useState<string | null>(null);
  const [selectedAccount, setSelectedAccount] = useState<any>(null);
  const [drawerLoading, setDrawerLoading] = useState(false);
  const [updatingStage, setUpdatingStage] = useState(false);

  useEffect(() => {
    fetchAccounts();
  }, [stageFilter, minScore]);

  const fetchAccounts = async () => {
    setLoading(true);
    try {
      const data = await apiClient.getAccounts(stageFilter || undefined, minScore);
      setAccounts(data);
    } catch (e) {
      console.error("Error fetching accounts:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleRowClick = async (id: string) => {
    setSelectedAccountId(id);
    setDrawerLoading(true);
    try {
      const detail = await apiClient.getAccount(id);
      
      // Fetch associated outreach drafts for this account to render in drawer
      const allDrafts = await apiClient.getOutreachDrafts();
      const acctDrafts = allDrafts.filter(d => d.account_id === id);
      
      setSelectedAccount({
        ...detail,
        drafts: acctDrafts
      });
    } catch (e) {
      console.error("Error fetching account detail:", e);
    } finally {
      setDrawerLoading(false);
    }
  };

  const handleStageChange = async (newStage: string) => {
    if (!selectedAccount) return;
    setUpdatingStage(true);
    try {
      await apiClient.updateAccount(selectedAccount.id, { stage: newStage });
      
      // Refresh local drawer state and full grid
      setSelectedAccount({ ...selectedAccount, stage: newStage });
      fetchAccounts();
    } catch (e) {
      console.error("Error updating stage:", e);
    } finally {
      setUpdatingStage(false);
    }
  };

  const getScoreClass = (score: number) => {
    if (score >= 80) return "badge-emerald";
    if (score >= 60) return "badge-amber";
    return "badge-crimson";
  };

  return (
    <div>
      <div style={{ marginBottom: "32px" }}>
        <h1 style={{ fontSize: "32px", fontWeight: 800 }}>Account Directory</h1>
        <p style={{ color: "var(--text-secondary)" }}>Eager relational GTM accounts crawled by agents, scored against active ICP requirements.</p>
      </div>

      {/* Filters Bar */}
      <div className="card" style={{ padding: "16px 24px", marginBottom: "24px", display: "flex", gap: "24px", alignItems: "center" }}>
        <span style={{ fontSize: "13px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-muted)", fontWeight: 600 }}>
          Filter Controls
        </span>
        
        <div style={{ display: "flex", gap: "16px", flexGrow: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <span style={{ fontSize: "14px", color: "var(--text-secondary)" }}>Lifecycle Stage</span>
            <select 
              className="select-input" 
              style={{ width: "160px", padding: "6px 12px" }}
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value)}
            >
              <option value="">All Stages</option>
              <option value="prospect">Prospect</option>
              <option value="engaged">Engaged</option>
              <option value="opportunity">Opportunity</option>
              <option value="customer">Customer</option>
              <option value="churned">Churned</option>
            </select>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: "8px", flexGrow: 1, maxWidth: "300px" }}>
            <span style={{ fontSize: "14px", color: "var(--text-secondary)", whiteSpace: "nowrap" }}>Min ICP Score</span>
            <input 
              type="range" 
              min="0" 
              max="100" 
              step="5"
              value={minScore}
              onChange={(e) => setMinScore(parseInt(e.target.value))}
              style={{ flexGrow: 1, accentColor: "var(--primary)" }}
            />
            <span style={{ color: "var(--primary)", fontWeight: 700, width: "32px", textAlign: "right" }}>{minScore}</span>
          </div>
        </div>
      </div>

      {/* Accounts Grid Table */}
      {loading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: "64px 0" }}>
          <Loader2 className="pulse-indicator" size={32} style={{ animation: "spin 1s linear infinite" }} />
        </div>
      ) : accounts.length === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: "48px 0" }}>
          <Building2 size={48} style={{ color: "var(--text-muted)", marginBottom: "16px" }} />
          <h3>No matching accounts found</h3>
          <p style={{ color: "var(--text-muted)" }}>Try modifying filters or execute a prospect run to fetch accounts.</p>
        </div>
      ) : (
        <div className="table-container">
          <table className="premium-table">
            <thead>
              <tr>
                <th>Company Name</th>
                <th>Domain</th>
                <th>Industry</th>
                <th>Headcount</th>
                <th>ICP Score</th>
                <th>Sales Stage</th>
                <th>Matching Reason</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {accounts.map((acct) => (
                <tr key={acct.id} onClick={() => handleRowClick(acct.id)}>
                  <td style={{ fontWeight: 600, display: "flex", alignItems: "center", gap: "10px" }}>
                    <Building2 size={16} style={{ color: "var(--primary)" }} />
                    {acct.name}
                  </td>
                  <td>
                    <a href={`https://${acct.domain}`} target="_blank" rel="noreferrer" style={{ color: "var(--text-secondary)", textDecoration: "none", display: "flex", alignItems: "center", gap: "4px" }}>
                      <Globe size={12} />
                      {acct.domain}
                    </a>
                  </td>
                  <td style={{ color: "var(--text-secondary)" }}>{acct.industry || "—"}</td>
                  <td>{acct.headcount ? acct.headcount.toLocaleString() : "—"}</td>
                  <td>
                    <span className={`badge ${getScoreClass(acct.icp_score)}`}>
                      <Star size={10} style={{ marginRight: "4px", fill: "currentColor" }} />
                      {acct.icp_score.toFixed(0)}
                    </span>
                  </td>
                  <td>
                    <span className="badge badge-primary" style={{ padding: "2px 8px" }}>
                      {acct.stage}
                    </span>
                  </td>
                  <td style={{ fontSize: "13px", color: "var(--text-secondary)", maxWidth: "300px", textOverflow: "ellipsis", overflow: "hidden", whiteSpace: "nowrap" }}>
                    {acct.icp_score_reason}
                  </td>
                  <td>
                    <ArrowRight size={14} style={{ color: "var(--text-muted)" }} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Details Slide-out Drawer */}
      {selectedAccountId && (
        <div className="drawer-backdrop" onClick={() => setSelectedAccountId(null)}>
          <div className="drawer" onClick={(e) => e.stopPropagation()}>
            <div className="drawer-header">
              <h2 style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <Building2 size={24} style={{ color: "var(--primary)" }} />
                {drawerLoading ? "Loading..." : selectedAccount?.name}
              </h2>
              <button 
                className="btn btn-secondary" 
                style={{ padding: "4px 8px" }}
                onClick={() => setSelectedAccountId(null)}
              >
                Close
              </button>
            </div>

            {drawerLoading ? (
              <div style={{ display: "flex", justifyContent: "center", padding: "64px 0" }}>
                <Loader2 className="pulse-indicator" size={32} style={{ animation: "spin 1s linear infinite" }} />
              </div>
            ) : selectedAccount && (
              <div className="drawer-content">
                {/* Account Header Metrics */}
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px" }}>
                  <div className="details-box">
                    <div className="details-box-title">Company Info</div>
                    <div style={{ color: "var(--text-secondary)" }}>
                      <div>Domain: <strong>{selectedAccount.domain}</strong></div>
                      <div>Industry: <strong>{selectedAccount.industry || "—"}</strong></div>
                      <div>Employees: <strong>{selectedAccount.headcount?.toLocaleString() || "—"}</strong></div>
                      <div>HQ: <strong>{selectedAccount.hq_city}, {selectedAccount.hq_country}</strong></div>
                    </div>
                  </div>
                  
                  <div className="details-box" style={{ borderLeft: "3px solid var(--primary)" }}>
                    <div className="details-box-title">ICP Scoring telemetry</div>
                    <div>
                      <span className={`badge ${getScoreClass(selectedAccount.icp_score)}`} style={{ marginBottom: "6px" }}>
                        Score: {selectedAccount.icp_score.toFixed(0)}
                      </span>
                      <p style={{ fontSize: "11px", color: "var(--text-secondary)", lineHeight: 1.4 }}>
                        {selectedAccount.icp_score_reason}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Stage Updater */}
                <div className="details-box" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <div className="details-box-title">Update Sales Stage</div>
                    <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>RLS context checks will apply to changes.</span>
                  </div>
                  <select
                    className="select-input"
                    style={{ width: "160px", padding: "6px 12px" }}
                    value={selectedAccount.stage}
                    onChange={(e) => handleStageChange(e.target.value)}
                    disabled={updatingStage}
                  >
                    <option value="prospect">Prospect</option>
                    <option value="engaged">Engaged</option>
                    <option value="opportunity">Opportunity</option>
                    <option value="customer">Customer</option>
                    <option value="churned">Churned</option>
                  </select>
                </div>

                {/* Enriched Contacts */}
                <div>
                  <h3 style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "15px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-secondary)", marginBottom: "12px" }}>
                    <UserCheck size={16} style={{ color: "var(--emerald)" }} />
                    Enriched Decision Makers ({selectedAccount.contacts?.length || 0})
                  </h3>
                  
                  {selectedAccount.contacts?.length === 0 ? (
                    <div className="details-box" style={{ textAlign: "center", color: "var(--text-muted)" }}>
                      No contacts enriched for this account yet.
                    </div>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                      {selectedAccount.contacts.map((c: any) => (
                        <div key={c.id} className="details-box" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                          <div>
                            <div style={{ fontWeight: 600 }}>{c.first_name} {c.last_name}</div>
                            <div style={{ fontSize: "12px", color: "var(--text-secondary)" }}>{c.title}</div>
                            <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>{c.email}</span>
                          </div>
                          {c.linkedin_url && (
                            <a 
                              href={c.linkedin_url} 
                              target="_blank" 
                              rel="noreferrer" 
                              className="btn btn-secondary" 
                              style={{ padding: "4px 8px", fontSize: "11px" }}
                            >
                              LinkedIn
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Intent Signals */}
                <div>
                  <h3 style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "15px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-secondary)", marginBottom: "12px" }}>
                    <Calendar size={16} style={{ color: "var(--primary)" }} />
                    Recent Intent Signals ({selectedAccount.signals?.length || 0})
                  </h3>
                  
                  {selectedAccount.signals?.length === 0 ? (
                    <div className="details-box" style={{ textAlign: "center", color: "var(--text-muted)" }}>
                      No signals recorded.
                    </div>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                      {selectedAccount.signals.map((s: any) => (
                        <div key={s.id} className="details-box">
                          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }}>
                            <span className="badge badge-emerald" style={{ fontSize: "10px", padding: "2px 6px" }}>{s.source}</span>
                            <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>
                              {new Date(s.captured_at).toLocaleDateString()}
                            </span>
                          </div>
                          <p style={{ color: "var(--text-secondary)", fontSize: "12px" }}>{s.summary}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Outreach Drafts */}
                <div>
                  <h3 style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "15px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-secondary)", marginBottom: "12px" }}>
                    <Mail size={16} style={{ color: "var(--primary)" }} />
                    AI Outreach Drafts ({selectedAccount.drafts?.length || 0})
                  </h3>

                  {selectedAccount.drafts?.length === 0 ? (
                    <div className="details-box" style={{ textAlign: "center", color: "var(--text-muted)" }}>
                      No outreach drafts generated yet. Trigger a prospecting run.
                    </div>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                      {selectedAccount.drafts.map((d: any) => (
                        <div key={d.id} className="details-box" style={{ borderLeft: "3px solid var(--primary)" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "6px" }}>
                            <span style={{ fontSize: "12px", color: "var(--text-secondary)", fontWeight: 600 }}>
                              To: {d.contact_name}
                            </span>
                            <span className="badge badge-primary" style={{ fontSize: "10px", padding: "2px 6px" }}>
                              Status: {d.confidence >= 0.8 ? "Ready" : "Needs Review"}
                            </span>
                          </div>
                          <div style={{ fontSize: "12px", color: "var(--text-primary)", fontWeight: 500, marginBottom: "4px" }}>
                            Subject: {d.subject}
                          </div>
                          <pre 
                            style={{ 
                              background: "hsla(224, 71%, 4%, 0.4)", 
                              padding: "10px", 
                              borderRadius: "4px", 
                              fontSize: "11px", 
                              fontFamily: "var(--font-body)",
                              whiteSpace: "pre-wrap",
                              color: "var(--text-secondary)",
                              lineHeight: 1.4
                            }}
                          >
                            {d.body}
                          </pre>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
