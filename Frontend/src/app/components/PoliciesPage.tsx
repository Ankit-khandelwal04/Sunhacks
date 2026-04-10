import { useEffect, useState } from "react";
import { GlassCard, SoftBadge } from "./GlassCard";
import { Plus, Trash2, Loader2, CheckCircle, AlertTriangle, Play } from "lucide-react";
import { policyApi, type NLPolicy } from "@/lib/api";

export function PoliciesPage() {
  const [policies, setPolicies] = useState<NLPolicy[]>([]);
  const [loading,  setLoading]  = useState(true);
  const [creating, setCreating] = useState(false);
  const [error,    setError]    = useState<string | null>(null);
  const [name,     setName]     = useState("");
  const [policy,   setPolicy]   = useState("");
  const [testAction, setTestAction] = useState("");
  const [testResult, setTestResult] = useState<{ nl_constraint: string; violations: { policy_name: string; reason: string }[]; summary: string } | null>(null);
  const [testing,  setTesting]  = useState(false);

  async function loadPolicies() {
    setLoading(true);
    try {
      const r = await policyApi.list();
      setPolicies(r.policies ?? []);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadPolicies(); }, []);

  async function create() {
    if (!name.trim() || !policy.trim()) { setError("Name and policy text are required."); return; }
    setCreating(true);
    setError(null);
    try {
      await policyApi.create(name.trim(), policy.trim());
      setName(""); setPolicy("");
      await loadPolicies();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setCreating(false);
    }
  }

  async function deactivate(id: string) {
    await policyApi.deactivate(id);
    await loadPolicies();
  }

  async function testPolicy() {
    if (!testAction.trim()) return;
    setTesting(true);
    setTestResult(null);
    try {
      const r = await policyApi.evaluate(testAction.trim());
      setTestResult(r);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Test failed");
    } finally {
      setTesting(false);
    }
  }

  const constraintColor = (c: string) =>
    c === "BLOCK" ? "#EF4444" : c === "WARN" ? "#F59E0B" : "#10B981";

  const EXAMPLE_POLICIES = [
    "Agents must not access financial data after 6 PM",
    "Block any external API calls with sensitive data",
    "Warn when agents delete database records",
    "Limit token usage to 500 per session",
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Policy Creator */}
        <GlassCard glass accent="indigo">
          <div className="flex items-center gap-2 mb-5">
            <div className="w-8 h-8 rounded-lg bg-[#4F46E5] flex items-center justify-center">
              <Plus className="w-4 h-4 text-white" />
            </div>
            <div>
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Policy-as-Code</h3>
              <p className="text-[#94A3B8]" style={{ fontSize: "12px" }}>Write governance policies in plain English</p>
            </div>
          </div>

          <div className="mb-4">
            <p className="text-[#64748B] mb-2" style={{ fontSize: "12px", fontWeight: 600 }}>Example policies</p>
            <div className="space-y-1.5">
              {EXAMPLE_POLICIES.map((p) => (
                <button
                  key={p}
                  onClick={() => setPolicy(p)}
                  className="w-full text-left px-3 py-2 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-[#64748B] hover:border-[#4F46E5] hover:bg-[#EEF2FF] hover:text-[#4F46E5] transition-all"
                  style={{ fontSize: "12px" }}
                >
                  "{p}"
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-3">
            <div>
              <label className="text-[#64748B] mb-1.5 block" style={{ fontSize: "12px", fontWeight: 600 }}>Policy Name</label>
              <input
                value={name} onChange={e => setName(e.target.value)}
                placeholder="e.g. No Financial Data After Hours"
                className="w-full px-3 py-2.5 rounded-xl border border-[#E2E8F0] bg-white text-[#0F172A] outline-none focus:border-[#4F46E5] transition-colors"
                style={{ fontSize: "13px" }}
              />
            </div>
            <div>
              <label className="text-[#64748B] mb-1.5 block" style={{ fontSize: "12px", fontWeight: 600 }}>Natural Language Policy</label>
              <textarea
                value={policy} onChange={e => setPolicy(e.target.value)}
                rows={3}
                placeholder="e.g. Agents must not access financial data after 6 PM"
                className="w-full px-3 py-2.5 rounded-xl border border-[#E2E8F0] bg-white text-[#0F172A] outline-none focus:border-[#4F46E5] transition-colors resize-none"
                style={{ fontSize: "13px" }}
              />
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626]" style={{ fontSize: "13px" }}>⚠ {error}</div>
            )}

            <button
              onClick={create} disabled={creating}
              className="w-full flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-[#4F46E5] text-white hover:bg-[#4338CA] transition-colors shadow-lg shadow-[#4F46E5]/25 disabled:opacity-60"
              style={{ fontSize: "14px", fontWeight: 600 }}
            >
              {creating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
              {creating ? "Creating…" : "Create Policy"}
            </button>
          </div>

          {/* Policy Tester */}
          <div className="mt-6 pt-6 border-t border-[#E2E8F0]">
            <p className="text-[#64748B] mb-2" style={{ fontSize: "12px", fontWeight: 600 }}>Test an Action Against Policies</p>
            <div className="flex gap-2">
              <input
                value={testAction} onChange={e => setTestAction(e.target.value)}
                placeholder="e.g. access financial records via external API"
                className="flex-1 px-3 py-2.5 rounded-xl border border-[#E2E8F0] bg-white text-[#0F172A] outline-none focus:border-[#4F46E5] transition-colors"
                style={{ fontSize: "13px" }}
                onKeyDown={e => e.key === "Enter" && testPolicy()}
              />
              <button
                onClick={testPolicy} disabled={testing || !testAction.trim()}
                className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0F172A] text-white hover:bg-[#1E293B] transition-colors disabled:opacity-60 shrink-0"
                style={{ fontSize: "13px", fontWeight: 600 }}
              >
                {testing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                Test
              </button>
            </div>

            {testResult && (
              <div className="mt-3 p-4 rounded-xl border" style={{ borderColor: constraintColor(testResult.nl_constraint), backgroundColor: `${constraintColor(testResult.nl_constraint)}10` }}>
                <div className="flex items-center gap-2 mb-2">
                  {testResult.nl_constraint === "BLOCK"
                    ? <AlertTriangle className="w-4 h-4" style={{ color: constraintColor(testResult.nl_constraint) }} />
                    : <CheckCircle className="w-4 h-4" style={{ color: constraintColor(testResult.nl_constraint) }} />}
                  <span style={{ fontSize: "13px", fontWeight: 700, color: constraintColor(testResult.nl_constraint) }}>
                    {testResult.nl_constraint}
                  </span>
                </div>
                <p className="text-[#475569]" style={{ fontSize: "12px" }}>{testResult.summary}</p>
                {testResult.violations.map((v, i) => (
                  <div key={i} className="mt-2 p-2 rounded-lg bg-white border border-[#E2E8F0]">
                    <p className="text-[#0F172A]" style={{ fontSize: "12px", fontWeight: 600 }}>{v.policy_name}</p>
                    <p className="text-[#64748B]" style={{ fontSize: "11px" }}>{v.reason}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </GlassCard>

        {/* Active Policies */}
        <GlassCard accent="emerald">
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-2">
              <div className="w-1 h-5 rounded-full bg-[#10B981]" />
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Active Policies</h3>
            </div>
            <span className="px-3 py-1 rounded-lg bg-[#10B981] text-white" style={{ fontSize: "12px", fontWeight: 700 }}>
              {policies.length} active
            </span>
          </div>

          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-6 h-6 text-[#4F46E5] animate-spin" />
            </div>
          ) : policies.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-10 text-center">
              <div className="w-14 h-14 rounded-2xl bg-[#F1F5F9] flex items-center justify-center mb-3">
                <Plus className="w-6 h-6 text-[#CBD5E1]" />
              </div>
              <p className="text-[#94A3B8]" style={{ fontSize: "13px" }}>No policies yet.</p>
              <p className="text-[#CBD5E1]" style={{ fontSize: "12px" }}>Create your first natural language policy.</p>
            </div>
          ) : (
            <div className="space-y-3 max-h-[600px] overflow-y-auto pr-1">
              {policies.map((p) => (
                <div key={p.id} className="p-4 rounded-xl bg-white border border-[#E2E8F0] hover:shadow-sm transition-all">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1 flex-wrap">
                        <span className="text-[#0F172A]" style={{ fontSize: "14px", fontWeight: 600 }}>{p.name}</span>
                        <SoftBadge
                          status={p.constraint === "BLOCK" ? "danger" : p.constraint === "WARN" ? "warning" : "success"}
                          label={p.constraint}
                        />
                        <span className="px-2 py-0.5 rounded-md bg-[#F1F5F9] text-[#64748B]" style={{ fontSize: "10px", fontWeight: 600 }}>{p.severity}</span>
                      </div>
                      <p className="text-[#64748B] italic mb-2" style={{ fontSize: "12px" }}>"{p.raw_policy}"</p>
                      <div className="flex flex-wrap gap-1.5">
                        {p.sensitivity && (
                          <span className="px-2 py-0.5 rounded-md bg-[#EEF2FF] text-[#4F46E5]" style={{ fontSize: "10px", fontWeight: 600 }}>
                            scope: {p.sensitivity}
                          </span>
                        )}
                        {p.target && (
                          <span className="px-2 py-0.5 rounded-md bg-[#F0FDF4] text-[#10B981]" style={{ fontSize: "10px", fontWeight: 600 }}>
                            target: {p.target}
                          </span>
                        )}
                        {p.time_window && (
                          <span className="px-2 py-0.5 rounded-md bg-[#FFFBEB] text-[#F59E0B]" style={{ fontSize: "10px", fontWeight: 600 }}>
                            ⏰ {p.time_window}
                          </span>
                        )}
                      </div>
                      <p className="text-[#CBD5E1] mt-2" style={{ fontSize: "10px" }}>{p.id} · {new Date(p.created_at).toLocaleString()}</p>
                    </div>
                    <button
                      onClick={() => deactivate(p.id)}
                      className="p-2 rounded-lg hover:bg-[#FEF2F2] transition-colors shrink-0"
                    >
                      <Trash2 className="w-4 h-4 text-[#CBD5E1] hover:text-[#EF4444]" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
