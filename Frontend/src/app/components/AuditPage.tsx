import { useEffect, useState } from "react";
import { GlassCard, SoftBadge } from "./GlassCard";
import { CheckCircle2, Circle, Clock, Search, FileText, Calendar, RefreshCw } from "lucide-react";
import { auditApi, type AuditEntry } from "@/lib/api";

const categoryColors: Record<string, string> = {
  ALLOW:  "#10B981",
  WARN:   "#F59E0B",
  BLOCK:  "#EF4444",
};

const complianceChecklist = [
  { id: 1, item: "Data privacy impact assessment completed", checked: true, framework: "GDPR" },
  { id: 2, item: "Model cards documented for all production models", checked: true, framework: "EU AI Act" },
  { id: 3, item: "Bias testing performed on protected attributes", checked: true, framework: "EU AI Act" },
  { id: 4, item: "Human oversight mechanism in place", checked: false, framework: "EU AI Act" },
  { id: 5, item: "Incident response plan for AI failures", checked: true, framework: "SOC2" },
  { id: 6, item: "Third-party model risk assessment", checked: false, framework: "NIST" },
  { id: 7, item: "Explainability documentation for high-risk models", checked: true, framework: "EU AI Act" },
  { id: 8, item: "Data retention policies aligned with regulations", checked: false, framework: "GDPR" },
];

const frameworkColors: Record<string, string> = {
  GDPR: "#4F46E5", "EU AI Act": "#10B981", SOC2: "#F59E0B", NIST: "#EF4444",
};

export function AuditPage() {
  const [entries, setEntries]    = useState<AuditEntry[]>([]);
  const [loading, setLoading]    = useState(true);
  const [error, setError]        = useState<string | null>(null);
  const [logFilter, setLogFilter]= useState("");
  const [decisionFilter, setDecisionFilter] = useState("");
  const [checks, setChecks]      = useState(complianceChecklist);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const r = await auditApi.history({ limit: 100, decision: decisionFilter || undefined });
      setEntries(r.entries ?? []);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [decisionFilter]);

  const filtered = entries.filter((e) =>
    e.action.toLowerCase().includes(logFilter.toLowerCase()) ||
    e.agent_id.toLowerCase().includes(logFilter.toLowerCase())
  );

  const completedCount = checks.filter((c) => c.checked).length;

  // Build audit timeline from real data
  const byDecision = { ALLOW: 0, WARN: 0, BLOCK: 0 };
  entries.forEach(e => { byDecision[e.decision] = (byDecision[e.decision] ?? 0) + 1; });

  return (
    <div className="space-y-6">
      {/* Stats row */}
      <div className="grid grid-cols-3 gap-4">
        {(["ALLOW", "WARN", "BLOCK"] as const).map((d) => (
          <div
            key={d}
            className="p-4 rounded-2xl border cursor-pointer transition-all"
            style={{
              backgroundColor: decisionFilter === d ? `${categoryColors[d]}15` : "white",
              borderColor: decisionFilter === d ? categoryColors[d] : "#E2E8F0",
            }}
            onClick={() => setDecisionFilter(decisionFilter === d ? "" : d)}
          >
            <p className="text-[#64748B]" style={{ fontSize: "12px", fontWeight: 600 }}>{d}</p>
            <p style={{ fontSize: "28px", fontWeight: 700, color: categoryColors[d] }}>
              {loading ? "—" : byDecision[d]}
            </p>
          </div>
        ))}
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626]" style={{ fontSize: "13px" }}>
          ⚠ {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Live Audit Log */}
        <GlassCard accent="slate">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <div className="w-1 h-5 rounded-full bg-[#64748B]" />
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Live Audit Log</h3>
            </div>
            <button onClick={load} className="p-1.5 rounded-lg hover:bg-[#F1F5F9] transition-colors">
              <RefreshCw className={`w-4 h-4 text-[#64748B] ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>

          <div className="flex items-center gap-2 mb-4">
            <div className="flex items-center gap-2 px-3 py-2 rounded-xl bg-[#F1F5F9] border border-[#E2E8F0] flex-1">
              <Search className="w-3.5 h-3.5 text-[#94A3B8]" />
              <input
                type="text" placeholder="Filter by action or agent…"
                className="bg-transparent border-none outline-none text-[#0F172A] placeholder-[#94A3B8] w-full"
                style={{ fontSize: "13px" }}
                value={logFilter} onChange={(e) => setLogFilter(e.target.value)}
              />
            </div>
            <select
              className="px-3 py-2 rounded-xl bg-white border border-[#E2E8F0] text-[#64748B] outline-none"
              style={{ fontSize: "13px" }}
              value={decisionFilter}
              onChange={(e) => setDecisionFilter(e.target.value)}
            >
              <option value="">All decisions</option>
              <option value="ALLOW">ALLOW</option>
              <option value="WARN">WARN</option>
              <option value="BLOCK">BLOCK</option>
            </select>
          </div>

          <div className="overflow-hidden rounded-xl border border-[#E2E8F0] max-h-96 overflow-y-auto">
            <table className="w-full">
              <thead className="sticky top-0">
                <tr className="bg-[#1E1B4B]">
                  <th className="text-left px-4 py-3 text-[#C7D2FE]" style={{ fontSize: "11px", fontWeight: 700 }}>Action</th>
                  <th className="text-left px-4 py-3 text-[#C7D2FE]" style={{ fontSize: "11px", fontWeight: 700 }}>Agent</th>
                  <th className="text-left px-4 py-3 text-[#C7D2FE]" style={{ fontSize: "11px", fontWeight: 700 }}>Risk</th>
                  <th className="text-left px-4 py-3 text-[#C7D2FE]" style={{ fontSize: "11px", fontWeight: 700 }}>Decision</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan={4} className="text-center py-6 text-[#94A3B8]" style={{ fontSize: "13px" }}>Loading…</td></tr>
                ) : filtered.length === 0 ? (
                  <tr><td colSpan={4} className="text-center py-6 text-[#94A3B8]" style={{ fontSize: "13px" }}>No entries match your filter.</td></tr>
                ) : filtered.map((entry) => (
                  <tr key={entry.id} className="border-t border-[#E2E8F0] hover:bg-[#F8FAFC] transition-colors">
                    <td className="px-4 py-3">
                      <span className="text-[#0F172A]" style={{ fontSize: "12px", fontWeight: 500 }}>
                        {entry.action.length > 45 ? entry.action.slice(0, 45) + "…" : entry.action}
                      </span>
                      <p className="text-[#94A3B8]" style={{ fontSize: "11px" }}>
                        {new Date(entry.timestamp).toLocaleString()}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-[#64748B]" style={{ fontSize: "12px" }}>{entry.agent_id}</td>
                    <td className="px-4 py-3">
                      <span
                        className="px-2 py-0.5 rounded-md text-white"
                        style={{ fontSize: "11px", fontWeight: 700, backgroundColor: entry.risk_score > 70 ? "#EF4444" : entry.risk_score > 30 ? "#F59E0B" : "#10B981" }}
                      >
                        {entry.risk_score}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <SoftBadge
                        status={entry.decision === "BLOCK" ? "danger" : entry.decision === "WARN" ? "warning" : "success"}
                        label={entry.decision}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>

        {/* Compliance Checklist (interactive, static) */}
        <GlassCard glass accent="emerald">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <div className="w-1 h-5 rounded-full bg-[#10B981]" />
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Compliance Checklist</h3>
            </div>
            <span className="px-3 py-1 rounded-lg bg-[#10B981] text-white" style={{ fontSize: "12px", fontWeight: 700 }}>
              {completedCount}/{checks.length}
            </span>
          </div>
          <div className="w-full bg-[#E2E8F0] rounded-full h-3 mb-5">
            <div className="bg-[#10B981] h-3 rounded-full transition-all duration-300 relative" style={{ width: `${(completedCount / checks.length) * 100}%` }}>
              <span className="absolute right-2 top-1/2 -translate-y-1/2 text-white" style={{ fontSize: "9px", fontWeight: 700 }}>
                {Math.round((completedCount / checks.length) * 100)}%
              </span>
            </div>
          </div>
          <div className="space-y-2">
            {checks.map((check) => (
              <div
                key={check.id}
                onClick={() => setChecks((p) => p.map((c) => c.id === check.id ? { ...c, checked: !c.checked } : c))}
                className={`flex items-center gap-3 p-3 rounded-xl cursor-pointer transition-all duration-150 ${check.checked ? "bg-[#F0FDF4] border border-[#BBF7D0]" : "bg-white border border-[#E2E8F0] hover:border-[#CBD5E1]"}`}
              >
                {check.checked
                  ? <CheckCircle2 className="w-5 h-5 text-[#10B981] shrink-0" />
                  : <Circle className="w-5 h-5 text-[#CBD5E1] shrink-0" />}
                <span className={`flex-1 ${check.checked ? "text-[#64748B] line-through" : "text-[#0F172A]"}`} style={{ fontSize: "13px", fontWeight: 500 }}>
                  {check.item}
                </span>
                <span className="shrink-0 px-2 py-0.5 rounded-md text-white" style={{ fontSize: "10px", fontWeight: 700, backgroundColor: frameworkColors[check.framework] || "#64748B" }}>
                  {check.framework}
                </span>
              </div>
            ))}
          </div>

          {/* Show compliance flags from recent BLOCKs */}
          {entries.filter(e => (e.compliance_flags?.length ?? 0) > 0).length > 0 && (
            <div className="mt-5">
              <p className="text-[#64748B] mb-2" style={{ fontSize: "12px", fontWeight: 600 }}>Recent Compliance Flags (from audit)</p>
              <div className="space-y-1.5">
                {Array.from(
                  new Set(
                    entries
                      .flatMap(e => e.compliance_flags ?? [])
                      .map(flag =>
                        typeof flag === "string"
                          ? flag
                          : (flag as { framework?: string; article?: string; title?: string })?.framework
                            ? `${(flag as { framework: string }).framework} ${(flag as { article?: string; title?: string }).article ?? ""}: ${(flag as { title?: string }).title ?? ""}`
                            : JSON.stringify(flag)
                      )
                  )
                ).slice(0, 5).map((flagStr, i) => (
                  <div key={i} className="flex items-center gap-2 p-2 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE]">
                    <FileText className="w-3.5 h-3.5 text-[#4F46E5] shrink-0" />
                    <span className="text-[#3730A3]" style={{ fontSize: "12px" }}>{flagStr}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
