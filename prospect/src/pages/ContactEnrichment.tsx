import React, { useState, useEffect } from "react";
import { Users, Mail, Globe, ArrowRight, ShieldCheck, Loader2, Link2 } from "lucide-react";
import { apiClient } from "../api/client.ts";

export default function ContactEnrichment() {
  const [contacts, setContacts] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchContacts();
  }, []);

  const fetchContacts = async () => {
    setLoading(true);
    try {
      const data = await apiClient.getContacts();
      setContacts(data);
    } catch (e) {
      console.error("Error fetching contacts:", e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div style={{ marginBottom: "32px" }}>
        <h1 style={{ fontSize: "32px", fontWeight: 800 }}>Contacts Directory</h1>
        <p style={{ color: "var(--text-secondary)" }}>Target personas discovered by our `enricher` agent based on target ICP requirements.</p>
      </div>

      {loading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: "64px 0" }}>
          <Loader2 className="pulse-indicator" size={32} style={{ animation: "spin 1s linear infinite" }} />
        </div>
      ) : contacts.length === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: "48px 0" }}>
          <Users size={48} style={{ color: "var(--text-muted)", marginBottom: "16px" }} />
          <h3>No enriched contacts discovered yet</h3>
          <p style={{ color: "var(--text-muted)" }}>Execute a prospect run to find target economic buyers in matching accounts.</p>
        </div>
      ) : (
        <div className="table-container">
          <table className="premium-table">
            <thead>
              <tr>
                <th>Full Name</th>
                <th>Target Job Title</th>
                <th>Corporate Email</th>
                <th>Seniority</th>
                <th>Department</th>
                <th>Enrichment Source</th>
                <th>Social Connections</th>
              </tr>
            </thead>
            <tbody>
              {contacts.map((c) => (
                <tr key={c.id}>
                  <td style={{ fontWeight: 600 }}>
                    {c.first_name} {c.last_name}
                  </td>
                  <td style={{ color: "var(--text-primary)" }}>{c.title || "—"}</td>
                  <td>
                    {c.email ? (
                      <span style={{ display: "inline-flex", alignItems: "center", gap: "6px", color: "var(--text-secondary)" }}>
                        <Mail size={12} />
                        {c.email}
                      </span>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>enriching...</span>
                    )}
                  </td>
                  <td>
                    <span className="badge badge-primary" style={{ fontSize: "11px", padding: "2px 8px" }}>
                      {c.seniority || "Senior"}
                    </span>
                  </td>
                  <td>
                    <span className="badge badge-primary" style={{ fontSize: "11px", padding: "2px 8px", background: "rgba(255, 255, 255, 0.05)", border: "1px solid var(--border-glass)" }}>
                      {c.department || "Engineering"}
                    </span>
                  </td>
                  <td>
                    <span className="badge badge-emerald" style={{ fontSize: "11px", padding: "2px 8px" }}>
                      Enriched (Apollo)
                    </span>
                  </td>
                  <td>
                    {c.linkedin_url ? (
                      <a 
                        href={c.linkedin_url} 
                        target="_blank" 
                        rel="noreferrer" 
                        style={{ display: "inline-flex", alignItems: "center", gap: "4px", color: "var(--primary)", textDecoration: "none", fontSize: "13px" }}
                      >
                        <Link2 size={12} />
                        LinkedIn
                      </a>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
