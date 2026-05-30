import React, { useState, useEffect } from "react";
import { BrowserRouter, Routes, Route, NavLink, Link } from "react-router-dom";
import { 
  Target, Users, Radio, Mail, Terminal, Settings, ShieldCheck, 
  HelpCircle, RefreshCw, Layers 
} from "lucide-react";

import { getActiveTenantId, setActiveTenantId } from "./api/client.ts";

// Import Page Components
import ICPBuilder from "./pages/ICPBuilder.tsx";
import AccountList from "./pages/AccountList.tsx";
import ContactEnrichment from "./pages/ContactEnrichment.tsx";
import SignalFeed from "./pages/SignalFeed.tsx";
import OutreachReview from "./pages/OutreachReview.tsx";
import AgentTrace from "./pages/AgentTrace.tsx";

function App() {
  const [activeTenant, setActiveTenant] = useState(getActiveTenantId());
  
  useEffect(() => {
    const handleTenantChange = () => {
      setActiveTenant(getActiveTenantId());
    };
    window.addEventListener("tenantChanged", handleTenantChange);
    return () => window.removeEventListener("tenantChanged", handleTenantChange);
  }, []);

  const handleTenantSelect = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setActiveTenantId(e.target.value);
  };

  return (
    <BrowserRouter>
      <div className="app-shell">
        {/* Sidebar Left */}
        <aside className="sidebar">
          <div className="sidebar-logo">
            <div className="pulse-indicator"></div>
            <span className="logo-text">Prospect Engine</span>
          </div>

          <nav style={{ flexGrow: 1 }}>
            <ul className="sidebar-menu">
              <li>
                <NavLink to="/" className={({ isActive }) => `menu-link ${isActive ? "active" : ""}`} end>
                  <Target size={18} />
                  <span>ICP Builder</span>
                </NavLink>
              </li>
              <li>
                <NavLink to="/accounts" className={({ isActive }) => `menu-link ${isActive ? "active" : ""}`}>
                  <Layers size={18} />
                  <span>Accounts Grid</span>
                </NavLink>
              </li>
              <li>
                <NavLink to="/contacts" className={({ isActive }) => `menu-link ${isActive ? "active" : ""}`}>
                  <Users size={18} />
                  <span>Contacts Directory</span>
                </NavLink>
              </li>
              <li>
                <NavLink to="/signals" className={({ isActive }) => `menu-link ${isActive ? "active" : ""}`}>
                  <Radio size={18} />
                  <span>Intent Signal Feed</span>
                </NavLink>
              </li>
              <li>
                <NavLink to="/outreach" className={({ isActive }) => `menu-link ${isActive ? "active" : ""}`}>
                  <Mail size={18} />
                  <span>Outreach Review</span>
                </NavLink>
              </li>
              <li>
                <NavLink to="/traces" className={({ isActive }) => `menu-link ${isActive ? "active" : ""}`}>
                  <Terminal size={18} />
                  <span>Agent Telemetry</span>
                </NavLink>
              </li>
            </ul>
          </nav>

          <div className="sidebar-footer">
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label" style={{ fontSize: "11px", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                Active Tenant Context
              </label>
              <select 
                className="tenant-selector" 
                value={activeTenant} 
                onChange={handleTenantSelect}
              >
                <option value="e98f0290-781a-464a-bd5c-ee7a8927dc00">Acme Corp (slug: acme)</option>
                <option value="f00f00f0-0000-0000-0000-000000000000">Dev Tenant B</option>
              </select>
            </div>
          </div>
        </aside>

        {/* Workspace Right */}
        <main className="workspace">
          <header className="top-bar">
            <div>
              <span style={{ fontSize: "12px", color: "var(--text-muted)", display: "flex", alignDirection: "row", alignItems: "center", gap: "6px" }}>
                <ShieldCheck size={14} style={{ color: "var(--emerald)" }} />
                PostgreSQL RLS Mode Active · Isolated Context
              </span>
            </div>
            
            <div style={{ display: "flex", gap: "16px", alignItems: "center" }}>
              <span style={{ fontSize: "13px", color: "var(--text-secondary)" }}>
                Model: <strong>GPT-4o (Structured)</strong>
              </span>
              <button 
                className="btn btn-secondary" 
                style={{ padding: "6px 12px", fontSize: "12px" }}
                onClick={() => window.location.reload()}
              >
                <RefreshCw size={12} />
                Refresh
              </button>
            </div>
          </header>

          <div className="workspace-content">
            <Routes>
              <Route path="/" element={<ICPBuilder />} />
              <Route path="/accounts" element={<AccountList />} />
              <Route path="/contacts" element={<ContactEnrichment />} />
              <Route path="/signals" element={<SignalFeed />} />
              <Route path="/outreach" element={<OutreachReview />} />
              <Route path="/traces" element={<AgentTrace />} />
              <Route path="/traces/:runId" element={<AgentTrace />} />
              <Route path="*" element={
                <div className="card" style={{ textAlign: "center", padding: "48px 0" }}>
                  <HelpCircle size={48} style={{ color: "var(--primary)", marginBottom: "16px" }} />
                  <h2>Page Not Found</h2>
                  <p style={{ color: "var(--text-secondary)", margin: "8px 0 24px" }}>
                    The resource or page you requested could not be located.
                  </p>
                  <Link to="/" className="btn btn-primary">Return to ICP Builder</Link>
                </div>
              } />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
