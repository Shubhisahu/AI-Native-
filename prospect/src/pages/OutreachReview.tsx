import React, { useState, useEffect } from "react";
import { Mail, Check, X, Edit, Save, Loader2, Award, ExternalLink, RefreshCw } from "lucide-react";
import { apiClient } from "../api/client.ts";

export default function OutreachReview() {
  const [drafts, setDrafts] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  
  // Inline edit state
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editSubject, setEditSubject] = useState("");
  const [editBody, setEditBody] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  // Stats
  const [approvedCount, setApprovedCount] = useState(0);
  const [rejectedCount, setRejectedCount] = useState(0);

  useEffect(() => {
    fetchDrafts();
  }, []);

  const fetchDrafts = async () => {
    setLoading(true);
    try {
      const data = await apiClient.getOutreachDrafts();
      setDrafts(data);
    } catch (e) {
      console.error("Error fetching drafts:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async (id: string) => {
    try {
      await apiClient.approveDraft(id);
      setDrafts(drafts.filter(d => d.id !== id));
      setApprovedCount(prev => prev + 1);
    } catch (e) {
      console.error("Error approving draft:", e);
    }
  };

  const handleReject = async (id: string) => {
    try {
      await apiClient.rejectDraft(id);
      setDrafts(drafts.filter(d => d.id !== id));
      setRejectedCount(prev => prev + 1);
    } catch (e) {
      console.error("Error rejecting draft:", e);
    }
  };

  const handleStartEdit = (d: any) => {
    setEditingId(d.id);
    setEditSubject(d.subject);
    setEditBody(d.body);
  };

  const handleSaveEdit = async (id: string) => {
    setSavingEdit(true);
    try {
      await apiClient.editDraft(id, { subject: editSubject, body: editBody });
      setDrafts(drafts.map(d => {
        if (d.id === id) {
          return { ...d, subject: editSubject, body: editBody };
        }
        return d;
      }));
      setEditingId(null);
    } catch (e) {
      console.error("Error editing draft:", e);
    } finally {
      setSavingEdit(false);
    }
  };

  return (
    <div>
      <div style={{ marginBottom: "32px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1 style={{ fontSize: "32px", fontWeight: 800 }}>Outreach Review Stack</h1>
          <p style={{ color: "var(--text-secondary)" }}>Review, edit, and approve agent-generated value hypotheses and cold emails before they are dispatched.</p>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 320px", gap: "32px" }}>
        
        {/* Left Side: Drafts Queue */}
        <div>
          {loading ? (
            <div style={{ display: "flex", justifyContent: "center", padding: "64px 0" }}>
              <Loader2 className="pulse-indicator" size={32} style={{ animation: "spin 1s linear infinite" }} />
            </div>
          ) : drafts.length === 0 ? (
            <div className="card" style={{ textAlign: "center", padding: "64px 0" }}>
              <Check size={48} style={{ color: "var(--emerald)", marginBottom: "16px" }} />
              <h3>Review Queue Clear</h3>
              <p style={{ color: "var(--text-secondary)", marginTop: "8px" }}>
                All generated campaigns have been reviewed. Trigger a prospecting loop to create new drafts.
              </p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
              {drafts.map((d) => (
                <div key={d.id} className="card" style={{ borderLeft: "4px solid var(--primary)" }}>
                  
                  {/* Draft Header */}
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "16px", borderBottom: "1px solid var(--border-glass)", paddingBottom: "12px" }}>
                    <div>
                      <h3 style={{ fontSize: "18px", color: "var(--text-primary)" }}>{d.contact_name}</h3>
                      <span style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
                        {d.contact_title} at <strong>{d.account_name}</strong>
                      </span>
                    </div>

                    <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                      <span className="badge badge-emerald" style={{ display: "flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                        <Award size={10} />
                        Confidence: {(d.confidence * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>

                  {/* Value Hypothesis */}
                  <div className="details-box" style={{ background: "hsla(263, 90%, 65%, 0.05)", borderLeft: "2px solid var(--primary)", marginBottom: "16px" }}>
                    <div className="details-box-title" style={{ fontSize: "12px", color: "var(--primary)" }}>
                      AI Motivator / Value Hypothesis
                    </div>
                    <p style={{ fontSize: "13px", color: "var(--text-secondary)" }}>
                      {d.value_hypothesis}
                    </p>
                  </div>

                  {/* Subject and Body - Render dynamic text areas if editing */}
                  {editingId === d.id ? (
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px", marginBottom: "20px" }}>
                      <div className="form-group">
                        <label className="form-label" style={{ fontSize: "12px" }}>Subject Line</label>
                        <input
                          type="text"
                          className="input-text"
                          value={editSubject}
                          onChange={(e) => setEditSubject(e.target.value)}
                        />
                      </div>
                      <div className="form-group">
                        <label className="form-label" style={{ fontSize: "12px" }}>Email Body</label>
                        <textarea
                          rows={8}
                          className="textarea-input"
                          value={editBody}
                          onChange={(e) => setEditBody(e.target.value)}
                          style={{ resize: "vertical", fontFamily: "var(--font-body)", fontSize: "13px", lineHeight: 1.4 }}
                        />
                      </div>
                    </div>
                  ) : (
                    <div style={{ background: "hsla(224, 71%, 4%, 0.4)", border: "1px solid var(--border-glass)", borderRadius: "6px", padding: "16px", marginBottom: "20px" }}>
                      <div style={{ fontSize: "13px", color: "var(--text-muted)", marginBottom: "4px" }}>Subject Line</div>
                      <div style={{ fontWeight: 600, color: "var(--text-primary)", fontSize: "14px", marginBottom: "12px" }}>
                        {d.subject}
                      </div>
                      <div style={{ fontSize: "13px", color: "var(--text-muted)", marginBottom: "4px" }}>Email Content</div>
                      <pre style={{ whiteSpace: "pre-wrap", fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--text-secondary)", lineHeight: 1.4 }}>
                        {d.body}
                      </pre>
                    </div>
                  )}

                  {/* Actions Bar */}
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <div>
                      {editingId === d.id ? (
                        <button 
                          className="btn btn-secondary" 
                          style={{ padding: "8px 16px", fontSize: "13px" }}
                          onClick={() => handleSaveEdit(d.id)}
                          disabled={savingEdit}
                        >
                          {savingEdit ? <Loader2 size={14} style={{ animation: "spin 1s linear" }} /> : <Save size={14} />}
                          Save Changes
                        </button>
                      ) : (
                        <button 
                          className="btn btn-secondary" 
                          style={{ padding: "8px 16px", fontSize: "13px" }}
                          onClick={() => handleStartEdit(d)}
                        >
                          <Edit size={14} />
                          Edit Copy
                        </button>
                      )}
                    </div>

                    <div style={{ display: "flex", gap: "12px" }}>
                      <button 
                        className="btn btn-secondary" 
                        style={{ borderColor: "var(--crimson)", color: "var(--crimson)", padding: "8px 16px", fontSize: "13px" }}
                        onClick={() => handleReject(d.id)}
                      >
                        <X size={14} />
                        Reject Draft
                      </button>
                      <button 
                        className="btn btn-primary" 
                        style={{ padding: "8px 24px", fontSize: "13px" }}
                        onClick={() => handleApprove(d.id)}
                      >
                        <Check size={14} />
                        Approve & Send
                      </button>
                    </div>
                  </div>

                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right Side: Telemetry Sidebar */}
        <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
          
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            <h3 style={{ fontSize: "15px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-secondary)" }}>
              Campaign Statistics
            </h3>
            
            <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span style={{ color: "var(--text-secondary)" }}>Pending in Queue</span>
                <span style={{ fontWeight: 700, color: "var(--primary)" }}>{drafts.length}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span style={{ color: "var(--text-secondary)" }}>Approved (Sent)</span>
                <span style={{ fontWeight: 700, color: "var(--emerald)" }}>{approvedCount}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span style={{ color: "var(--text-secondary)" }}>Rejected</span>
                <span style={{ fontWeight: 700, color: "var(--crimson)" }}>{rejectedCount}</span>
              </div>
            </div>
          </div>

          <div className="card" style={{ borderLeft: "3px solid var(--emerald)", background: "rgba(16, 185, 129, 0.02)" }}>
            <h4 style={{ color: "var(--emerald)", marginBottom: "8px", fontSize: "14px", fontWeight: 700 }}>
              Human in the Loop Security
            </h4>
            <p style={{ fontSize: "12px", color: "var(--text-secondary)", lineHeight: 1.4 }}>
              Outreach Writer automatically flags drafts that score under a 70% confidence index, or are aimed at VIP enterprise targets, forcing manual gatekeeper verification.
            </p>
          </div>

        </div>

      </div>
    </div>
  );
}
