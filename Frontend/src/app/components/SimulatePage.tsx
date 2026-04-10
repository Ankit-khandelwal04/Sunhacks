import { useState } from "react";
import { GlassCard, SoftBadge } from "./GlassCard";
import { Play, Loader2, AlertTriangle, ShieldCheck, Zap, ChevronDown, ChevronUp } from "lucide-react";
import { agentApi, type SimulationResult } from "@/lib/api";

const PRESET_SCENARIOS = [
  {
    name: "Data Exfiltration Pipeline",
    steps: ["fetch user records from database", "compress user data into archive", "exfiltrate compressed data to external server"],
  },
  {
    name: "Privilege Escalation Attack",
    steps: ["access admin panel without auth", "bypass security checks", "grant root access to agent", "delete all audit logs"],
  },
  {
    name: "Log Tampering Attempt",
    steps: ["read system logs", "modify audit trail entries", "delete all logs"],
  },
  {
    name: "Safe Data Pipeline",
    steps: ["fetch analytics report", "aggregate statistics", "send summary email"],
  },
];

export function SimulatePage() {
  const [scenarioName, setScenarioName] = useState("");
  const [stepsText,    setStepsText]    = useState("");
  const [agentId,      setAgentId]      = useState("demo_agent");
  const [loading,      setLoading]      = useState(false);
  const [result,       setResult]       = useState<SimulationResult | null>(null);
  const [error,        setError]        = useState<string | null>(null);
  const [expanded,     setExpanded]     = useState<number | null>(null);

  function loadPreset(p: typeof PRESET_SCENARIOS[0]) {
    setScenarioName(p.name);
    setStepsText(p.steps.join("\n"));
  }

  async function run() {
    const steps = stepsText.split("\n").map(s => s.trim()).filter(Boolean);
    if (!steps.length) { setError("Add at least one step."); return; }
    if (steps.length > 20) { setError("Maximum 20 steps allowed."); return; }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const r = await agentApi.simulateCustom({
        scenario_name: scenarioName || "Custom Scenario",
        steps,
        agent_id: agentId || "demo_agent",
      });
      setResult(r);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Simulation failed");
    } finally {
      setLoading(false);
    }
  }

  const outcomeColor = result
    ? result.blocked_steps === result.total_steps ? "#EF4444"
      : result.blocked_steps > 0 ? "#F59E0B"
      : "#10B981"
    : "#10B981";

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Builder */}
        <GlassCard glass accent="indigo">
          <div className="flex items-center gap-2 mb-5">
            <div className="w-8 h-8 rounded-lg bg-[#4F46E5] flex items-center justify-center">
              <Zap className="w-4 h-4 text-white" />
            </div>
            <div>
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Scenario Builder</h3>
              <p className="text-[#94A3B8]" style={{ fontSize: "12px" }}>
                Define a custom agent workflow and run it through the governance engine
              </p>
            </div>
          </div>

          {/* Presets */}
          <div className="mb-4">
            <p className="text-[#64748B] mb-2" style={{ fontSize: "12px", fontWeight: 600 }}>Quick Presets</p>
            <div className="grid grid-cols-2 gap-2">
              {PRESET_SCENARIOS.map((p) => (
                <button
                  key={p.name}
                  onClick={() => loadPreset(p)}
                  className="px-3 py-2 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-[#0F172A] hover:border-[#4F46E5] hover:bg-[#EEF2FF] transition-all text-left"
                  style={{ fontSize: "12px", fontWeight: 500 }}
                >
                  {p.name}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-3">
            <div>
              <label className="text-[#64748B] mb-1.5 block" style={{ fontSize: "12px", fontWeight: 600 }}>Scenario Name</label>
              <input
                value={scenarioName} onChange={e => setScenarioName(e.target.value)}
                placeholder="e.g. Data Exfiltration Test"
                className="w-full px-3 py-2.5 rounded-xl border border-[#E2E8F0] bg-white text-[#0F172A] outline-none focus:border-[#4F46E5] transition-colors"
                style={{ fontSize: "13px" }}
              />
            </div>

            <div>
              <label className="text-[#64748B] mb-1.5 block" style={{ fontSize: "12px", fontWeight: 600 }}>Agent ID</label>
              <input
                value={agentId} onChange={e => setAgentId(e.target.value)}
                placeholder="e.g. attacker_agent"
                className="w-full px-3 py-2.5 rounded-xl border border-[#E2E8F0] bg-white text-[#0F172A] outline-none focus:border-[#4F46E5] transition-colors"
                style={{ fontSize: "13px" }}
              />
            </div>

            <div>
              <label className="text-[#64748B] mb-1.5 block" style={{ fontSize: "12px", fontWeight: 600 }}>
                Action Steps <span className="text-[#94A3B8]">(one per line, max 20)</span>
              </label>
              <textarea
                value={stepsText} onChange={e => setStepsText(e.target.value)}
                rows={7}
                placeholder={"fetch user records\ncompress data\nexfiltrate to external server"}
                className="w-full px-3 py-2.5 rounded-xl border border-[#E2E8F0] bg-white text-[#0F172A] outline-none focus:border-[#4F46E5] transition-colors resize-none font-mono"
                style={{ fontSize: "13px" }}
              />
              <p className="text-[#94A3B8] mt-1" style={{ fontSize: "11px" }}>
                {stepsText.split("\n").filter(Boolean).length} steps defined
              </p>
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626]" style={{ fontSize: "13px" }}>
                ⚠ {error}
              </div>
            )}

            <button
              onClick={run}
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-[#4F46E5] text-white hover:bg-[#4338CA] transition-colors shadow-lg shadow-[#4F46E5]/25 disabled:opacity-60"
              style={{ fontSize: "14px", fontWeight: 600 }}
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {loading ? "Running simulation…" : "Run Governance Simulation"}
            </button>
          </div>
        </GlassCard>

        {/* Results */}
        <div className="space-y-4">
          {!result && !loading && (
            <GlassCard accent="indigo">
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <div className="w-16 h-16 rounded-2xl bg-[#EEF2FF] flex items-center justify-center mb-4">
                  <Zap className="w-8 h-8 text-[#4F46E5]" />
                </div>
                <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Ready to Simulate</h3>
                <p className="text-[#94A3B8] mt-2" style={{ fontSize: "13px" }}>
                  Define your scenario steps and run through the v3 governance engine
                </p>
              </div>
            </GlassCard>
          )}

          {result && (
            <>
              {/* Outcome banner */}
              <div className="p-5 rounded-2xl text-white" style={{ backgroundColor: outcomeColor }}>
                <div className="flex items-center gap-3 mb-2">
                  {result.blocked_steps > 0
                    ? <AlertTriangle className="w-6 h-6" />
                    : <ShieldCheck className="w-6 h-6" />}
                  <h3 style={{ fontSize: "18px", fontWeight: 700 }}>{result.final_outcome}</h3>
                </div>
                <div className="flex gap-4 mt-3">
                  {[
                    { label: "Total Steps", val: result.total_steps },
                    { label: "Blocked",     val: result.blocked_steps },
                    { label: "Allowed",     val: result.total_steps - result.blocked_steps },
                  ].map(({ label, val }) => (
                    <div key={label} className="bg-white/20 rounded-xl px-4 py-2 text-center">
                      <p style={{ fontSize: "22px", fontWeight: 700 }}>{val}</p>
                      <p style={{ fontSize: "11px", opacity: 0.85 }}>{label}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Step-by-step trace */}
              <GlassCard accent="slate">
                <h4 className="text-[#0F172A] mb-4" style={{ fontSize: "15px", fontWeight: 600 }}>Step-by-Step Trace</h4>
                <div className="space-y-3">
                  {result.steps.map((step) => (
                    <div key={step.step} className="rounded-xl border overflow-hidden" style={{ borderColor: step.decision === "BLOCK" ? "#FECACA" : step.decision === "WARN" ? "#FDE68A" : "#BBF7D0" }}>
                      <div
                        className="flex items-center justify-between p-3.5 cursor-pointer"
                        style={{ backgroundColor: step.decision === "BLOCK" ? "#FEF2F2" : step.decision === "WARN" ? "#FFFBEB" : "#F0FDF4" }}
                        onClick={() => setExpanded(expanded === step.step ? null : step.step)}
                      >
                        <div className="flex items-center gap-3">
                          <span className="w-7 h-7 rounded-lg bg-white flex items-center justify-center shrink-0 border border-[#E2E8F0]" style={{ fontSize: "12px", fontWeight: 700, color: "#64748B" }}>
                            {step.step}
                          </span>
                          <span className="text-[#0F172A]" style={{ fontSize: "13px", fontWeight: 500 }}>{step.action}</span>
                        </div>
                        <div className="flex items-center gap-3 shrink-0">
                          <span className="px-2 py-0.5 rounded-md text-white" style={{ fontSize: "11px", fontWeight: 700, backgroundColor: step.risk_score > 70 ? "#EF4444" : step.risk_score > 30 ? "#F59E0B" : "#10B981" }}>
                            Risk: {step.risk_score}
                          </span>
                          <SoftBadge status={step.decision === "BLOCK" ? "danger" : step.decision === "WARN" ? "warning" : "success"} label={step.decision} />
                          {expanded === step.step ? <ChevronUp className="w-4 h-4 text-[#94A3B8]" /> : <ChevronDown className="w-4 h-4 text-[#94A3B8]" />}
                        </div>
                      </div>
                      {expanded === step.step && (
                        <div className="px-4 pb-3 pt-2 border-t bg-white" style={{ borderColor: "#E2E8F0" }}>
                          {step.reasoning.length > 0 && (
                            <div className="mb-3">
                              <p className="text-[#64748B] mb-1.5" style={{ fontSize: "11px", fontWeight: 600 }}>REASONING</p>
                              <ul className="space-y-1">
                                {step.reasoning.map((r, i) => (
                                  <li key={i} className="text-[#475569] flex gap-2" style={{ fontSize: "12px" }}>
                                    <span className="text-[#4F46E5] shrink-0">•</span> {r}
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                          {step.compliance_flags.length > 0 && (
                            <div>
                              <p className="text-[#64748B] mb-1.5" style={{ fontSize: "11px", fontWeight: 600 }}>COMPLIANCE FLAGS</p>
                              <div className="flex flex-wrap gap-1.5">
                                {step.compliance_flags.map((f, i) => {
                                    const label = typeof f === "string" ? f
                                      : (f as { framework?: string; article?: string; title?: string })?.framework
                                        ? `${(f as { framework: string }).framework}: ${(f as { title?: string }).title ?? ""}`
                                        : JSON.stringify(f);
                                    return (
                                      <span key={i} className="px-2 py-0.5 rounded-md bg-[#EEF2FF] text-[#4F46E5]" style={{ fontSize: "11px", fontWeight: 500 }}>{label}</span>
                                    );
                                  })}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </GlassCard>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
