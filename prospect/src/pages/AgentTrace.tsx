import React, { useState, useEffect } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { 
  Terminal, Play, Clock, Sparkles, Award, DollarSign, 
  Cpu, AlertCircle, CheckCircle2, ChevronRight, Loader2, ArrowLeft
} from "lucide-react";
import { apiClient } from "../api/client.ts";

export default function AgentTrace() {
  const { runId } = useParams<{ runId: string }>();
  const navigate = useNavigate();
  
  const [runs, setRuns] = useState<any[]>([]);
  const [activeRun, setActiveRun] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [polling, setPolling] = useState(false);

  useEffect(() => {
    if (!runId) {
      fetchRuns();
      setActiveRun(null);
    } else {
      fetchRunDetail(runId);
    }
  }, [runId]);

  // Polling for active runs
  useEffect(() => {
    let interval: any;
    if (activeRun && (activeRun.status === "running" || activeRun.status === "queued")) {
      setPolling(true);
      interval = setInterval(() => {
        fetchRunDetail(runId!, true);
      }, 2500); // Poll every 2.5s
    } else {
      setPolling(false);
    }
    return () => clearInterval(interval);
  }, [activeRun]);

  const fetchRuns = async () => {
    setLoading(true);
    try {
      const data = await apiClient.getProspectRuns();
      setRuns(data);
    } catch (e) {
      console.error("Error fetching runs:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchRunDetail = async (id: string, isSilent = false) => {
    if (!isSilent) setLoading(true);
    try {
      const data = await apiClient.getProspectRun(id);
      setActiveRun(data);
    } catch (e) {
      console.error("Error fetching run details:", e);
    } finally {
      if (!isSilent) setLoading(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "completed":
        return <span className="badge badge-emerald"><CheckCircle2 size={12} style={{ marginRight: "4px" }} />Completed</span>;
      case "running":
        return <span className="badge badge-primary"><Loader2 size={12} style={{ marginRight: "4px", animation: "spin 1s linear infinite" }} />Running</span>;
      case "needs_review":
        return <span className="badge badge-amber"><AlertCircle size={12} style={{ marginRight: "4px" }} />Needs Review</span>;
      default:
        return <span className="badge badge-crimson"><AlertCircle size={12} style={{ marginRight: "4px" }} />Failed</span>;
    }
  };

  // --- Directory View (List all runs) ---
  if (!runId) {
    return (
      <div>
        <div style={{ marginBottom: "32px" }}>
          <h1 style={{ fontSize: "32px", fontWeight: 800 }}>Agent Telemetry Center</h1>
          <p style={{ color: "var(--text-secondary)" }}>Live logs and historical audit records of stateful LangGraph agent pipelines.</p>
        </div>

        {loading ? (
          <div style={{ display: "flex", justifyContent: "center", padding: "64px 0" }}>
            <Loader2 className="pulse-indicator" size={32} style={{ animation: "spin 1s linear infinite" }} />
          </div>
        ) : runs.length === 0 ? (
          <div className="card" style={{ textAlign: "center", padding: "48px 0" }}>
            <Terminal size={48} style={{ color: "var(--text-muted)", marginBottom: "16px" }} />
            <h3>No agent runs recorded</h3>
            <p style={{ color: "var(--text-secondary)", marginTop: "8px", marginBottom: "20px" }}>
              Configure a profile and trigger a prospecting run to see live agent outputs.
            </p>
            <Link to="/" className="btn btn-primary">Go to ICP Builder</Link>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            {runs.map((run) => (
              <div 
                key={run.run_id} 
                className="card"
                style={{ 
                  display: "flex", 
                  justifyContent: "space-between", 
                  alignItems: "center",
                  cursor: "pointer"
                }}
                onClick={() => navigate(`/traces/${run.run_id}`)}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "24px" }}>
                  <div className="step-number-node" style={{ width: "48px", height: "48px", color: "var(--primary)" }}>
                    <Cpu size={20} />
                  </div>
                  <div>
                    <h4 style={{ fontSize: "16px", marginBottom: "4px" }}>
                      Run ID: <span style={{ fontFamily: "monospace", fontSize: "13px", color: "var(--primary)" }}>{run.run_id.substring(0, 8)}...</span>
                    </h4>
                    <div style={{ display: "flex", gap: "12px", fontSize: "12px", color: "var(--text-secondary)" }}>
                      <span>Started: <strong>{new Date(run.created_at).toLocaleString()}</strong></span>
                      <span>•</span>
                      <span>Latency: <strong>{(run.latency_ms / 1000).toFixed(1)}s</strong></span>
                    </div>
                  </div>
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: "24px" }}>
                  <div style={{ display: "flex", gap: "16px", fontSize: "13px", color: "var(--text-secondary)" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                      <Award size={14} style={{ color: "var(--primary)" }} />
                      <span>{run.total_tokens?.toLocaleString() || 0} tokens</span>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                      <DollarSign size={14} style={{ color: "var(--emerald)" }} />
                      <span>${(run.total_cost_usd || 0).toFixed(4)}</span>
                    </div>
                  </div>
                  {getStatusBadge(run.status)}
                  <ChevronRight size={16} style={{ color: "var(--text-muted)" }} />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  // --- Detailed Run View (Vertical Timeline) ---
  return (
    <div>
      <div style={{ marginBottom: "32px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <button 
            className="btn btn-secondary" 
            style={{ padding: "6px 12px", fontSize: "12px", marginBottom: "16px" }}
            onClick={() => navigate("/traces")}
          >
            <ArrowLeft size={12} />
            Back to Telemetry Directory
          </button>
          
          <h1 style={{ fontSize: "32px", fontWeight: 800 }}>
            Run Telemetry Timeline
          </h1>
          <p style={{ color: "var(--text-secondary)" }}>
            Real-time multi-step state transitions and trace telemetry recorded for run <span style={{ fontFamily: "monospace", color: "var(--primary)" }}>{runId}</span>.
          </p>
        </div>

        {polling && (
          <div style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "13px", color: "var(--primary)" }}>
            <Loader2 size={16} style={{ animation: "spin 1s linear infinite" }} />
            <span>Polling for live agent steps...</span>
          </div>
        )}
      </div>

      {loading && !activeRun ? (
        <div style={{ display: "flex", justifyContent: "center", padding: "64px 0" }}>
          <Loader2 className="pulse-indicator" size={32} style={{ animation: "spin 1s linear infinite" }} />
        </div>
      ) : activeRun && (
        <div style={{ display: "flex", flexDirection: "column", gap: "32px" }}>
          
          {/* Header Summary Card */}
          <div className="card grid-cols-3" style={{ background: "var(--primary-glow)", borderColor: "var(--border-glass-glow)" }}>
            <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
              <span style={{ fontSize: "12px", textTransform: "uppercase", color: "var(--text-muted)" }}>Execution Status</span>
              <div style={{ display: "flex", alignItems: "center", gap: "10px", marginTop: "4px" }}>
                {getStatusBadge(activeRun.status)}
              </div>
            </div>
            
            <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
              <span style={{ fontSize: "12px", textTransform: "uppercase", color: "var(--text-muted)" }}>API Cost & Token load</span>
              <div style={{ display: "flex", alignItems: "center", gap: "16px", marginTop: "4px", fontWeight: 700 }}>
                <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                  <Cpu size={14} style={{ color: "var(--primary)" }} />
                  {activeRun.total_tokens?.toLocaleString() || 0}
                </span>
                <span style={{ display: "flex", alignItems: "center", gap: "4px", color: "var(--emerald)" }}>
                  <DollarSign size={14} />
                  ${(activeRun.total_cost_usd || 0).toFixed(4)}
                </span>
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
              <span style={{ fontSize: "12px", textTransform: "uppercase", color: "var(--text-muted)" }}>Total Run Latency</span>
              <div style={{ display: "flex", alignItems: "center", gap: "6px", marginTop: "4px", fontWeight: 700 }}>
                <Clock size={14} />
                {(activeRun.latency_ms / 1000).toFixed(1)} seconds
              </div>
            </div>
          </div>

          {/* Vertical Steps Timeline */}
          <div className="timeline">
            {activeRun.steps?.length === 0 ? (
              <div className="card" style={{ textAlign: "center", padding: "32px 0" }}>
                <Loader2 size={24} style={{ animation: "spin 1s linear infinite", margin: "0 auto 12px" }} />
                <p style={{ color: "var(--text-secondary)" }}>Spawning background container... waiting for initial step inputs</p>
              </div>
            ) : (
              activeRun.steps.map((step: any) => (
                <div key={step.step_number} className="timeline-step">
                  <div className="step-number-node">
                    {step.step_number}
                  </div>
                  
                  <div className="step-card">
                    <div className="step-header">
                      <span className="step-title">
                        Node: {step.agent.toUpperCase()}
                      </span>
                      <span className="step-time">
                        {new Date(step.timestamp).toLocaleTimeString()}
                      </span>
                    </div>

                    <p className="step-reasoning">
                      {step.reasoning}
                    </p>

                    <div className="step-details-grid">
                      <div className="details-box">
                        <div className="details-box-title">Tool Invocations</div>
                        <div style={{ fontFamily: "monospace", fontSize: "12px", color: "var(--primary)" }}>
                          {step.tool_name || "Internal State Mapping"}
                        </div>
                        <div style={{ marginTop: "8px", maxHeight: "150px", overflowY: "auto" }}>
                          <pre className="details-code" style={{ fontSize: "11px" }}>
                            {JSON.stringify(step.tool_input, null, 2)}
                          </pre>
                        </div>
                      </div>

                      <div className="details-box">
                        <div className="details-box-title">Tool Output Summary</div>
                        <div style={{ maxHeight: "150px", overflowY: "auto" }}>
                          <pre className="details-code" style={{ fontSize: "11px" }}>
                            {JSON.stringify(step.tool_output, null, 2)}
                          </pre>
                        </div>
                      </div>
                    </div>

                  </div>
                </div>
              ))
            )}
          </div>

        </div>
      )}
    </div>
  );
}
