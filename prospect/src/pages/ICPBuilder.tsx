import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Target, Play, Plus, Loader2, Sparkles, Check } from "lucide-react";
import { apiClient } from "../api/client.ts";

export default function ICPBuilder() {
  const navigate = useNavigate();
  const [icps, setIcps] = useState<any[]>([]);
  const [selectedIcp, setSelectedIcp] = useState<any>(null);
  
  // Form states
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [industries, setIndustries] = useState<string[]>([]);
  const [headcountMin, setHeadcountMin] = useState(50);
  const [headcountMax, setHeadcountMax] = useState(500);
  const [revenueMin, setRevenueMin] = useState(5000000);
  const [revenueMax, setRevenueMax] = useState(50000000);
  const [personas, setPersonas] = useState<string[]>([]);
  const [newPersona, setNewPersona] = useState("");
  
  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    fetchICPs();
  }, []);

  const fetchICPs = async () => {
    setLoading(true);
    try {
      const data = await apiClient.getICPs();
      setIcps(data);
      if (data.length > 0) {
        handleSelectICP(data[0]);
      }
    } catch (e) {
      console.error("Error fetching ICPs:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectICP = (icp: any) => {
    setSelectedIcp(icp);
    setName(icp.name);
    setDescription(icp.description || "");
    setIndustries(icp.firmographics?.industries || []);
    setHeadcountMin(icp.firmographics?.headcount_min || 50);
    setHeadcountMax(icp.firmographics?.headcount_max || 500);
    setRevenueMin(icp.firmographics?.revenue_min || 1000000);
    setRevenueMax(icp.firmographics?.revenue_max || 10000000);
    setPersonas(icp.persona_titles || []);
  };

  const handleAddPersona = (e: React.FormEvent) => {
    e.preventDefault();
    if (newPersona.trim() && !personas.includes(newPersona.trim())) {
      setPersonas([...personas, newPersona.trim()]);
      setNewPersona("");
    }
  };

  const handleRemovePersona = (title: string) => {
    setPersonas(personas.filter(p => p !== title));
  };

  const handleIndustryToggle = (ind: string) => {
    if (industries.includes(ind)) {
      setIndustries(industries.filter(i => i !== ind));
    } else {
      setIndustries([...industries, ind]);
    }
  };

  const handleCreateNew = () => {
    setSelectedIcp(null);
    setName("New ICP Target Profile");
    setDescription("Define a custom B2B target market segment...");
    setIndustries([]);
    setHeadcountMin(10);
    setHeadcountMax(100);
    setPersonas([]);
  };

  const handleSaveAndRun = async () => {
    setRunning(true);
    try {
      let activeIcpId = selectedIcp?.id;
      
      // Save ICP if new or modified
      const payload = {
        name,
        description,
        firmographics: {
          industries,
          headcount_min: headcountMin,
          headcount_max: headcountMax,
          revenue_min: revenueMin,
          revenue_max: revenueMax
        },
        persona_titles: personas,
        intent_signals: [
          { type: "job_posting", min_strength: 0.6 }
        ]
      };

      if (!activeIcpId) {
        const newIcp = await apiClient.createICP(payload);
        activeIcpId = newIcp.id;
      } else {
        await apiClient.createICP(payload); // Mock update or fallback
      }

      // Trigger the background prospect execution!
      const runRes = await apiClient.triggerProspectRun(activeIcpId);
      
      // Navigate to the live Agent Trace timeline view
      navigate(`/traces/${runRes.run_id}`);
    } catch (e) {
      console.error("Error triggering prospecting run:", e);
      alert("Failed to trigger prospecting run. Make sure your database is connected.");
    } finally {
      setRunning(false);
    }
  };

  const industryOptions = ["Software", "SaaS", "Technology", "Financial Services", "Fintech", "Banking", "Healthcare", "E-commerce"];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "32px" }}>
        <div>
          <h1 style={{ fontSize: "32px", fontWeight: 800 }}>Ideal Customer Profiles</h1>
          <p style={{ color: "var(--text-secondary)" }}>Define matching segments and trigger multi-node autonomous prospecting runs.</p>
        </div>
        <button className="btn btn-secondary" onClick={handleCreateNew}>
          <Plus size={16} />
          Create New ICP
        </button>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "300px 1fr", gap: "32px" }}>
        {/* Left Side: ICP List */}
        <div style={{ display: "flex", flexColumn: "row", flexDirection: "column", gap: "16px" }}>
          <h3 style={{ fontSize: "14px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-muted)" }}>
            Profile Templates
          </h3>
          
          {loading ? (
            <div style={{ display: "flex", justifyContent: "center", padding: "32px 0" }}>
              <Loader2 className="pulse-indicator" size={24} style={{ animation: "spin 1s linear infinite" }} />
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              {icps.map((i) => (
                <div 
                  key={i.id}
                  className={`card ${selectedIcp?.id === i.id ? "active-card" : ""}`}
                  style={{ 
                    cursor: "pointer", 
                    padding: "16px",
                    borderLeft: selectedIcp?.id === i.id ? "3px solid var(--primary)" : "1px solid var(--border-glass)",
                    background: selectedIcp?.id === i.id ? "var(--primary-glow)" : "var(--bg-glass)"
                  }}
                  onClick={() => handleSelectICP(i)}
                >
                  <h4 style={{ fontSize: "16px", marginBottom: "4px" }}>{i.name}</h4>
                  <p style={{ fontSize: "12px", color: "var(--text-secondary)", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
                    {i.description}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right Side: ICP Form */}
        <div className="card" style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
          <div>
            <h3 style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "20px" }}>
              <Target size={20} style={{ color: "var(--primary)" }} />
              Configure Target Parameters
            </h3>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "24px" }}>
            <div className="form-group">
              <label className="form-label">ICP Name</label>
              <input 
                type="text" 
                className="input-text" 
                value={name} 
                onChange={(e) => setName(e.target.value)} 
                placeholder="e.g. Enterprise Security Targets"
              />
            </div>
            
            <div className="form-group">
              <label className="form-label">Brief Description</label>
              <input 
                type="text" 
                className="input-text" 
                value={description} 
                onChange={(e) => setDescription(e.target.value)} 
                placeholder="e.g. Focus on high-compliance software developers in US"
              />
            </div>
          </div>

          <hr style={{ borderColor: "var(--border-glass)" }} />

          {/* Firmographics */}
          <div>
            <h4 style={{ fontSize: "15px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-secondary)", marginBottom: "16px" }}>
              1. Firmographics Target Filters
            </h4>
            
            <div className="form-group">
              <label className="form-label">Target Industries</label>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "10px" }}>
                {industryOptions.map((ind) => {
                  const active = industries.includes(ind);
                  return (
                    <button
                      key={ind}
                      type="button"
                      className="btn"
                      style={{
                        padding: "6px 12px",
                        fontSize: "13px",
                        background: active ? "var(--primary-glow)" : "var(--bg-glass-solid)",
                        border: active ? "1px solid var(--primary)" : "1px solid var(--border-glass)",
                        color: active ? "var(--text-primary)" : "var(--text-secondary)",
                      }}
                      onClick={() => handleIndustryToggle(ind)}
                    >
                      {active && <Check size={12} style={{ marginRight: "4px" }} />}
                      {ind}
                    </button>
                  );
                })}
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "32px", marginTop: "24px" }}>
              <div className="form-group">
                <label className="form-label" style={{ display: "flex", justifyContent: "space-between" }}>
                  <span>Headcount Bracket</span>
                  <span style={{ color: "var(--primary)" }}>{headcountMin} – {headcountMax} staff</span>
                </label>
                <div style={{ display: "flex", gap: "16px", alignItems: "center" }}>
                  <input 
                    type="range" 
                    min="10" 
                    max="10000" 
                    step="50"
                    value={headcountMin}
                    onChange={(e) => setHeadcountMin(parseInt(e.target.value))}
                    style={{ flexGrow: 1, accentColor: "var(--primary)" }}
                  />
                  <input 
                    type="range" 
                    min="50" 
                    max="10000" 
                    step="50"
                    value={headcountMax}
                    onChange={(e) => setHeadcountMax(parseInt(e.target.value))}
                    style={{ flexGrow: 1, accentColor: "var(--primary)" }}
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label" style={{ display: "flex", justifyContent: "space-between" }}>
                  <span>Annual Revenue Limit</span>
                  <span style={{ color: "var(--primary)" }}>${(revenueMin / 1000000).toFixed(0)}M – ${(revenueMax / 1000000).toFixed(0)}M</span>
                </label>
                <div style={{ display: "flex", gap: "16px", alignItems: "center" }}>
                  <input 
                    type="range" 
                    min="1000000" 
                    max="100000000" 
                    step="1000000"
                    value={revenueMin}
                    onChange={(e) => setRevenueMin(parseInt(e.target.value))}
                    style={{ flexGrow: 1, accentColor: "var(--primary)" }}
                  />
                  <input 
                    type="range" 
                    min="5000000" 
                    max="1000000000" 
                    step="5000000"
                    value={revenueMax}
                    onChange={(e) => setRevenueMax(parseInt(e.target.value))}
                    style={{ flexGrow: 1, accentColor: "var(--primary)" }}
                  />
                </div>
              </div>
            </div>
          </div>

          <hr style={{ borderColor: "var(--border-glass)" }} />

          {/* Decision Makers Personas */}
          <div>
            <h4 style={{ fontSize: "15px", textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-secondary)", marginBottom: "16px" }}>
              2. Target Persona Titles
            </h4>
            
            <form onSubmit={handleAddPersona} style={{ display: "flex", gap: "12px", marginBottom: "16px" }}>
              <input
                type="text"
                className="input-text"
                value={newPersona}
                onChange={(e) => setNewPersona(e.target.value)}
                placeholder="e.g. VP of Security, CISO, Infrastructure Lead"
                style={{ flexGrow: 1 }}
              />
              <button type="submit" className="btn btn-secondary">Add Title</button>
            </form>

            <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
              {personas.length === 0 ? (
                <span style={{ color: "var(--text-muted)", fontSize: "13px" }}>No persona titles specified yet. Add one above.</span>
              ) : (
                personas.map((title) => (
                  <span 
                    key={title}
                    className="badge badge-primary"
                    style={{ cursor: "pointer", display: "inline-flex", gap: "6px", alignItems: "center", padding: "6px 12px" }}
                    onClick={() => handleRemovePersona(title)}
                  >
                    {title}
                    <span style={{ fontWeight: 800 }}>×</span>
                  </span>
                ))
              )}
            </div>
          </div>

          <hr style={{ borderColor: "var(--border-glass)" }} />

          {/* Trigger Button */}
          <div style={{ display: "flex", justifyContent: "flex-end" }}>
            <button 
              className="btn btn-primary" 
              style={{ padding: "16px 36px", fontSize: "16px" }}
              onClick={handleSaveAndRun}
              disabled={running || personas.length === 0}
            >
              {running ? (
                <>
                  <Loader2 size={18} style={{ animation: "spin 1s linear infinite" }} />
                  Launching Agents...
                </>
              ) : (
                <>
                  <Sparkles size={18} />
                  Trigger Prospecting Loop
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
