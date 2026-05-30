import React, { useState, useEffect } from "react";
import { Radio, Building2, Calendar, Loader2, Sparkles, TrendingUp } from "lucide-react";
import { apiClient } from "../api/client.ts";

export default function SignalFeed() {
  const [signals, setSignals] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [typeFilter, setTypeFilter] = useState("");

  useEffect(() => {
    fetchSignals();
  }, [typeFilter]);

  const fetchSignals = async () => {
    setLoading(true);
    try {
      const data = await apiClient.getSignals(undefined, typeFilter || undefined);
      setSignals(data);
    } catch (e) {
      console.error("Error fetching signals:", e);
    } finally {
      setLoading(false);
    }
  };

  const getSignalBadgeClass = (type: string) => {
    switch (type) {
      case "funding": return "badge-emerald";
      case "job_posting": return "badge-primary";
      case "web_visit": return "badge-amber";
      default: return "badge-primary";
    }
  };

  return (
    <div>
      <div style={{ marginBottom: "32px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1 style={{ fontSize: "32px", fontWeight: 800 }}>Intent Signal Feed</h1>
          <p style={{ color: "var(--text-secondary)" }}>Chronological list of buying triggers collected from B2B datasets and categorized by agents.</p>
        </div>
      </div>

      {/* Filter Options */}
      <div className="card" style={{ padding: "16px 24px", marginBottom: "24px", display: "flex", gap: "24px", alignItems: "center" }}>
        <span style={{ fontSize: "13px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-muted)", fontWeight: 600 }}>
          Filter Signal Type
        </span>
        <div style={{ display: "flex", gap: "10px" }}>
          {["", "job_posting", "funding", "web_visit", "tech_install", "news"].map((type) => {
            const active = typeFilter === type;
            const label = type === "" ? "All Signals" : type.replace("_", " ");
            return (
              <button
                key={type}
                className="btn"
                style={{
                  padding: "6px 12px",
                  fontSize: "13px",
                  background: active ? "var(--primary-glow)" : "var(--bg-glass-solid)",
                  border: active ? "1px solid var(--primary)" : "1px solid var(--border-glass)",
                  color: active ? "var(--text-primary)" : "var(--text-secondary)"
                }}
                onClick={() => setTypeFilter(type)}
              >
                {label}
              </button>
            );
          })}
        </div>
      </div>

      {loading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: "64px 0" }}>
          <Loader2 className="pulse-indicator" size={32} style={{ animation: "spin 1s linear infinite" }} />
        </div>
      ) : signals.length === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: "48px 0" }}>
          <Radio size={48} style={{ color: "var(--text-muted)", marginBottom: "16px" }} />
          <h3>No signals present</h3>
          <p style={{ color: "var(--text-muted)" }}>Try clearing filters or execute a prospecting run to fetch new intent logs.</p>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
          {signals.map((sig) => (
            <div key={sig.id} className="card feed-item" style={{ borderLeftWidth: "4px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "12px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                  <span className="badge badge-primary" style={{ display: "flex", alignItems: "center", gap: "6px", fontWeight: 700 }}>
                    <Building2 size={12} />
                    {sig.account_name}
                  </span>
                  <span className={`badge ${getSignalBadgeClass(sig.signal_type)}`}>
                    {sig.signal_type.replace("_", " ")}
                  </span>
                </div>
                
                <span style={{ fontSize: "12px", color: "var(--text-muted)", display: "flex", alignItems: "center", gap: "6px" }}>
                  <Calendar size={12} />
                  {new Date(sig.captured_at).toLocaleString()}
                </span>
              </div>

              <p style={{ fontSize: "15px", color: "var(--text-primary)", fontWeight: 500, marginBottom: "12px" }}>
                {sig.summary}
              </p>

              <div style={{ display: "grid", gridTemplateColumns: "200px 1fr", gap: "24px", alignItems: "center", background: "hsla(224, 71%, 10%, 0.2)", padding: "10px", borderRadius: "6px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "12px", color: "var(--text-secondary)" }}>
                  <TrendingUp size={14} style={{ color: "var(--emerald)" }} />
                  <span>Signal Strength: <strong>{(sig.strength * 100).toFixed(0)}%</strong></span>
                </div>
                
                <div className="strength-bar-track" style={{ height: "4px", margin: 0 }}>
                  <div 
                    className="strength-bar-fill" 
                    style={{ width: `${sig.strength * 100}%` }}
                  ></div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
