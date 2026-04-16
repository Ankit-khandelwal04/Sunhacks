import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { GlassCard, StatusBadge, SoftBadge } from "./GlassCard";
import { SystemStatusCard } from "./SystemStatusCard";
import {
  ShieldCheck, AlertTriangle, TrendingUp, Activity,
  ArrowUpRight, ArrowDownRight, Sparkles, ChevronRight, Eye, RefreshCw,
} from "lucide-react";
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart,
} from "recharts";
import { auditApi, agentApi, type AuditStats, type AuditEntry, type TrustScore } from "@/lib/api";

export function DashboardPage() {
  const navigate = useNavigate();
  const [stats, setStats]   = useState<AuditStats | null>(null);
  const [history, setHistory] = useState<AuditEntry[]>([]);
  const [trust, setTrust]   = useState<TrustScore[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]   = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [s, h, t] = await Promise.all([
        auditApi.stats(),
        auditApi.history({ limit: 50 }),
        agentApi.allTrust(),
      ]);
      setStats(s);
      setHistory(h.entries ?? []);
      setTrust(t.agents ?? []);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load data");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  // Build risk trend from audit history (group by 10-entry buckets)
  const riskTrend = (() => {
    if (!history.length) return [];
    const buckets = 6;
    const size = Math.ceil(history.length / buckets);
    return Array.from({ length: buckets }, (_, i) => {
      const slice = history.slice(i * size, (i + 1) * size);
      const avg = slice.length ? Math.round(slice.reduce((s, e) => s + e.risk_score, 0) / slice.length) : 0;
      return { month: `Batch ${i + 1}`, score: avg };
    }).filter(b => b.score > 0);
  })();

  // Compliance by decision
  const complianceData = stats ? [
    { name: "ALLOW", pass: stats.allowed, fail: 0 },
    { name: "WARN",  pass: 0, fail: stats.warned },
    { name: "BLOCK", pass: 0, fail: stats.blocked },
  ] : [];

  // Recent alerts from real audit history
  const recentAlerts = history.slice(0, 5).map((e) => ({
    id: e.id,
    message: `Agent "${e.agent_id}": ${e.action.slice(0, 60)}${e.action.length > 60 ? "…" : ""}`,
    severity: e.decision === "BLOCK" ? "danger" as const : e.decision === "WARN" ? "warning" as const : "success" as const,
    time: new Date(e.timestamp).toLocaleString(),
    entry: e, // Store full entry for navigation
  }));

  const severityBg: Record<string, string> = {
    danger:  "bg-[#FEF2F2] border-l-[3px] border-l-[#EF4444]",
    warning: "bg-[#FFFBEB] border-l-[3px] border-l-[#F59E0B]",
    success: "bg-[#F0FDF4] border-l-[3px] border-l-[#10B981]",
    info:    "bg-[#EEF2FF] border-l-[3px] border-l-[#4F46E5]",
  };

  const riskScore = stats ? Math.round(stats.avg_risk) : 0;
  const complianceRate = stats?.total ? Math.round(((stats.allowed + stats.warned) / stats.total) * 100) : 0;

  // Handle event click - navigate to audit page with filter
  const handleEventClick = (alert: typeof recentAlerts[0]) => {
    navigate(`/audit?agent=${encodeURIComponent(alert.entry.agent_id)}`);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div />
        <button
          onClick={load}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[#EEF2FF] text-[#4F46E5] hover:bg-[#C7D2FE] transition-colors"
          style={{ fontSize: "13px", fontWeight: 600 }}
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626]" style={{ fontSize: "13px" }}>
          ⚠ Backend not reachable: {error}. Make sure the FastAPI server is running on port 8000.
        </div>
      )}

      {/* System Status Banner & Live Metrics */}
      <SystemStatusCard />

      {/* KPI Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <GlassCard glass accent="indigo">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[#64748B]" style={{ fontSize: "13px", fontWeight: 500 }}>Avg Risk Score</p>
              <p className="text-[#0F172A] mt-1" style={{ fontSize: "32px", fontWeight: 700 }}>
                {loading ? "—" : riskScore}
              </p>
              <div className="flex items-center gap-1 mt-1">
                {riskScore < 50 ? <ArrowDownRight className="w-3.5 h-3.5 text-[#10B981]" /> : <ArrowUpRight className="w-3.5 h-3.5 text-[#EF4444]" />}
                <span className={riskScore < 50 ? "text-[#10B981]" : "text-[#EF4444]"} style={{ fontSize: "12px", fontWeight: 600 }}>
                  {riskScore < 30 ? "LOW" : riskScore < 70 ? "MEDIUM" : "HIGH"} risk
                </span>
              </div>
            </div>
            <div className="w-11 h-11 rounded-xl bg-[#4F46E5] flex items-center justify-center shadow-lg shadow-[#4F46E5]/25">
              <ShieldCheck className="w-5 h-5 text-white" />
            </div>
          </div>
          <div className="mt-4 w-full bg-[#E2E8F0] rounded-full h-2.5">
            <div className="bg-[#10B981] h-2.5 rounded-full" style={{ width: `${riskScore}%` }} />
          </div>
        </GlassCard>

        <GlassCard glass accent="emerald">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[#64748B]" style={{ fontSize: "13px", fontWeight: 500 }}>Total Evaluations</p>
              <p className="text-[#0F172A] mt-1" style={{ fontSize: "32px", fontWeight: 700 }}>
                {loading ? "—" : (stats?.total ?? 0)}
              </p>
              <div className="flex items-center gap-1 mt-1">
                <ArrowUpRight className="w-3.5 h-3.5 text-[#10B981]" />
                <span className="text-[#10B981]" style={{ fontSize: "12px", fontWeight: 600 }}>
                  {stats?.allowed ?? 0} allowed
                </span>
              </div>
            </div>
            <div className="w-11 h-11 rounded-xl bg-[#10B981] flex items-center justify-center shadow-lg shadow-[#10B981]/25">
              <Activity className="w-5 h-5 text-white" />
            </div>
          </div>
        </GlassCard>

        <GlassCard glass accent="red">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[#64748B]" style={{ fontSize: "13px", fontWeight: 500 }}>BLOCK Events</p>
              <p className="text-[#0F172A] mt-1" style={{ fontSize: "32px", fontWeight: 700 }}>
                {loading ? "—" : (stats?.blocked ?? 0)}
              </p>
              <div className="flex items-center gap-1 mt-1">
                <ArrowUpRight className="w-3.5 h-3.5 text-[#EF4444]" />
                <span className="text-[#EF4444]" style={{ fontSize: "12px", fontWeight: 600 }}>
                  {stats?.high_risk ?? 0} high-risk
                </span>
              </div>
            </div>
            <div className="w-11 h-11 rounded-xl bg-[#EF4444] flex items-center justify-center shadow-lg shadow-[#EF4444]/25">
              <AlertTriangle className="w-5 h-5 text-white" />
            </div>
          </div>
        </GlassCard>

        <GlassCard glass accent="amber">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[#64748B]" style={{ fontSize: "13px", fontWeight: 500 }}>Compliance Rate</p>
              <p className="text-[#0F172A] mt-1" style={{ fontSize: "32px", fontWeight: 700 }}>
                {loading ? "—" : `${complianceRate}%`}
              </p>
              <div className="flex items-center gap-1 mt-1">
                <ArrowUpRight className="w-3.5 h-3.5 text-[#10B981]" />
                <span className="text-[#10B981]" style={{ fontSize: "12px", fontWeight: 600 }}>
                  {stats?.warned ?? 0} warnings
                </span>
              </div>
            </div>
            <div className="w-11 h-11 rounded-xl bg-[#F59E0B] flex items-center justify-center shadow-lg shadow-[#F59E0B]/25">
              <TrendingUp className="w-5 h-5 text-white" />
            </div>
          </div>
        </GlassCard>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <GlassCard accent="indigo">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2">
              <div className="w-1 h-5 rounded-full bg-[#4F46E5]" />
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Risk Score Trend</h3>
            </div>
            <span className="text-[#64748B]" style={{ fontSize: "12px" }}>Live from audit</span>
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={riskTrend}>
              <defs>
                <linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="#4F46E5" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#4F46E5" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="month" tick={{ fill: "#94A3B8", fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: "#94A3B8", fontSize: 12 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: "white", border: "1px solid #C7D2FE", borderRadius: 12 }} />
              <Area type="monotone" dataKey="score" stroke="#4F46E5" strokeWidth={2.5} fill="url(#riskFill)" dot={{ fill: "#4F46E5", stroke: "white", strokeWidth: 2, r: 4 }} />
            </AreaChart>
          </ResponsiveContainer>
        </GlassCard>

        <GlassCard accent="emerald">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2">
              <div className="w-1 h-5 rounded-full bg-[#10B981]" />
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Decision Distribution</h3>
            </div>
            <StatusBadge status="success" label="Live data" />
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={complianceData} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="name" tick={{ fill: "#94A3B8", fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: "#94A3B8", fontSize: 12 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: "white", border: "1px solid #E2E8F0", borderRadius: 12 }} />
              <Bar dataKey="pass" fill="#10B981" radius={[6, 6, 0, 0]} />
              <Bar dataKey="fail" fill="#EF4444" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </GlassCard>
      </div>

      {/* Bottom Row */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2">
          <GlassCard accent="red">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className="w-1 h-5 rounded-full bg-[#EF4444]" />
                <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Recent Governance Events</h3>
              </div>
              <button 
                onClick={() => navigate('/audit')}
                className="flex items-center gap-1 text-[#4F46E5] hover:text-[#4338CA] transition-colors" 
                style={{ fontSize: "13px", fontWeight: 600 }}
              >
                View All <ChevronRight className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-2.5">
              {loading ? (
                <p className="text-[#94A3B8] text-center py-4" style={{ fontSize: "13px" }}>Loading events…</p>
              ) : recentAlerts.length === 0 ? (
                <p className="text-[#94A3B8] text-center py-4" style={{ fontSize: "13px" }}>No events yet. Run an agent evaluation to see results here.</p>
              ) : recentAlerts.map((alert) => (
                <div 
                  key={alert.id} 
                  onClick={() => handleEventClick(alert)}
                  className={`flex items-center justify-between p-3.5 rounded-xl ${severityBg[alert.severity]} hover:shadow-md transition-all cursor-pointer group`}
                >
                  <div className="flex items-center gap-3">
                    <span className="text-[#0F172A] group-hover:text-[#4F46E5] transition-colors" style={{ fontSize: "13px", fontWeight: 500 }}>{alert.message}</span>
                  </div>
                  <div className="flex items-center gap-3 shrink-0 ml-4">
                    <SoftBadge status={alert.severity === "danger" ? "danger" : alert.severity === "warning" ? "warning" : "success"} label={alert.severity === "danger" ? "BLOCK" : alert.severity === "warning" ? "WARN" : "ALLOW"} />
                    <span className="text-[#94A3B8]" style={{ fontSize: "11px" }}>{alert.time}</span>
                    <Eye className="w-3.5 h-3.5 text-[#CBD5E1] group-hover:text-[#4F46E5] transition-colors" />
                  </div>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>

        <GlassCard glass accent="indigo" className="relative overflow-hidden">
          <div className="flex items-center gap-2 mb-4">
            <div className="w-7 h-7 rounded-lg bg-[#4F46E5] flex items-center justify-center">
              <Sparkles className="w-3.5 h-3.5 text-white" />
            </div>
            <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Agent Trust Scores</h3>
          </div>
          <div className="space-y-2">
            {loading ? (
              <p className="text-[#94A3B8] text-center py-4" style={{ fontSize: "13px" }}>Loading…</p>
            ) : trust.length === 0 ? (
              <p className="text-[#94A3B8] text-center py-4" style={{ fontSize: "13px" }}>No agents tracked yet.</p>
            ) : trust.slice(0, 5).map((t) => (
              <div key={t.agent_id} className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] flex items-center justify-between">
                <div>
                  <p className="text-[#0F172A]" style={{ fontSize: "13px", fontWeight: 600 }}>{t.agent_id}</p>
                  <p className="text-[#94A3B8]" style={{ fontSize: "11px" }}>{t.total_actions} actions</p>
                </div>
                <div className="flex items-center gap-2">
                  <div className="text-right">
                    <p style={{ fontSize: "18px", fontWeight: 700, color: t.trust_score >= 75 ? "#10B981" : t.trust_score >= 40 ? "#F59E0B" : "#EF4444" }}>
                      {t.trust_score}
                    </p>
                  </div>
                  <SoftBadge
                    status={t.level === "TRUSTED" ? "success" : t.level === "CAUTION" ? "warning" : "danger"}
                    label={t.level}
                  />
                </div>
              </div>
            ))}
          </div>
          {stats && (
            <div className="mt-4 p-3 rounded-xl bg-[#EEF2FF] border border-[#C7D2FE]">
              <p className="text-[#4F46E5]" style={{ fontSize: "12px", fontWeight: 600 }}>Platform Summary</p>
              <p className="text-[#3730A3] mt-1" style={{ fontSize: "13px" }}>
                {stats.total} total evaluations · {stats.blocked} blocked · avg risk {stats.avg_risk}
              </p>
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
