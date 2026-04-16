import { useEffect, useState } from "react";
import { GlassCard } from "./GlassCard";
import {
  IndianRupee, TrendingUp, TrendingDown, AlertTriangle, ShieldCheck,
  BarChart3, RefreshCw, CheckCircle,
} from "lucide-react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, BarChart, Bar,
} from "recharts";
import { reportApi, type BusinessReport } from "@/lib/api";

const RISK_BREAKDOWN_COLORS = ["#EF4444", "#F59E0B", "#4F46E5", "#64748B"];

export function CeoReportPage() {
  const [report, setReport] = useState<BusinessReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]   = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const r = await reportApi.summary();
      setReport(r);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  // Build trend data from top_risks array
  const riskBreakdown = report ? [
    { name: "High Risk Events", value: report.high_risk_percentage, color: "#EF4444" },
    { name: "Warnings",         value: report.warned_actions,       color: "#F59E0B" },
    { name: "Allowed",          value: report.allowed_actions,      color: "#10B981" },
    { name: "Blocked",          value: report.blocked_actions,      color: "#4F46E5" },
  ].filter(d => d.value > 0) : [];

  // ROI from trust_summary
  const roiData = report?.top_agents_by_risk?.slice(0, 4).map(a => ({
    category: a.agent_id.slice(0, 16),
    value: a.blocks,
  })) ?? [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between p-6 rounded-2xl bg-[#1E1B4B]">
        <div>
          <h2 className="text-white" style={{ fontSize: "22px", fontWeight: 700 }}>
            Executive AI Governance Report
          </h2>
          <p className="text-[#A5B4FC] mt-1" style={{ fontSize: "14px" }}>
            {report?.period ?? "All Time"} · Generated {report?.report_date ?? "—"}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={async () => {
              try {
                const response = await fetch('http://localhost:8000/api/v1/report/download');
                if (!response.ok) throw new Error('Download failed');
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `CEO_Report_${new Date().toISOString().split('T')[0]}.xlsx`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
              } catch (err) {
                console.error('Download error:', err);
                alert('Failed to download report');
              }
            }}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#10B981] text-white hover:bg-[#059669] transition-colors"
            style={{ fontSize: "14px", fontWeight: 600 }}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Download Excel
          </button>
          <button
            onClick={load}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white text-[#1E1B4B] hover:bg-[#F1F5F9] transition-colors"
            style={{ fontSize: "14px", fontWeight: 600 }}
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            Refresh Report
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626]" style={{ fontSize: "13px" }}>
          ⚠ {error}
        </div>
      )}

      {/* Impact Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {[
          {
            label: "Risk Exposure",
            value: report?.risk_exposure ?? "—",
            sub: `${report?.high_risk_percentage ?? 0}% high-risk events`,
            color: "#EF4444", icon: AlertTriangle,
          },
          {
            label: "Loss Prevented",
            value: report?.estimated_loss_prevented ?? "—",
            sub: `${report?.blocked_actions ?? 0} actions blocked`,
            color: "#10B981", icon: ShieldCheck,
          },
          {
            label: "Total Evaluations",
            value: String(report?.total_requests ?? "—"),
            sub: `${report?.allowed_actions ?? 0} allowed`,
            color: "#4F46E5", icon: BarChart3,
          },
          {
            label: "Avg Compliance",
            value: report ? `${Math.round(((report.allowed_actions + report.warned_actions) / Math.max(report.total_requests, 1)) * 100)}%` : "—",
            sub: `${report?.warned_actions ?? 0} warnings`,
            color: "#F59E0B", icon: IndianRupee,
          },
        ].map(({ label, value, sub, color, icon: Icon }) => (
          <div key={label} className="rounded-2xl overflow-hidden">
            <div className="px-5 py-3 flex items-center gap-2" style={{ backgroundColor: color }}>
              <Icon className="w-4 h-4 text-white" />
              <span className="text-white" style={{ fontSize: "12px", fontWeight: 600 }}>{label}</span>
            </div>
            <div className="bg-white border border-t-0 border-[#E2E8F0] rounded-b-2xl px-5 py-4">
              <p className="text-[#0F172A]" style={{ fontSize: "26px", fontWeight: 700 }}>
                {loading ? "…" : value}
              </p>
              <p className="mt-1" style={{ fontSize: "12px", fontWeight: 500, color }}>{sub}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2">
          <GlassCard accent="red">
            <div className="flex items-center gap-2 mb-6">
              <div className="w-1 h-5 rounded-full bg-[#EF4444]" />
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Top Risk Factors</h3>
            </div>
            {report?.top_risks && report.top_risks.length > 0 && report.top_risks[0] !== "No high-risk actions detected" ? (
              <div className="space-y-3">
                {report.top_risks.map((risk, i) => (
                  <div key={i} className="flex items-center gap-3 p-3 rounded-xl bg-[#FEF2F2] border border-[#FECACA]">
                    <div className="w-7 h-7 rounded-lg bg-[#EF4444] flex items-center justify-center shrink-0">
                      <span className="text-white" style={{ fontSize: "12px", fontWeight: 700 }}>#{i + 1}</span>
                    </div>
                    <span className="text-[#0F172A] capitalize" style={{ fontSize: "14px", fontWeight: 500 }}>{risk}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="flex items-center gap-3 p-4 rounded-xl bg-[#F0FDF4] border border-[#BBF7D0]">
                <CheckCircle className="w-5 h-5 text-[#10B981]" />
                <p className="text-[#166534]" style={{ fontSize: "14px" }}>No high-risk actions detected. Governance posture is healthy.</p>
              </div>
            )}

            {/* Top agents risk table */}
            {report?.top_agents_by_risk && report.top_agents_by_risk.length > 0 && (
              <div className="mt-4">
                <p className="text-[#64748B] mb-3" style={{ fontSize: "13px", fontWeight: 600 }}>Top Agents by Risk</p>
                <div className="space-y-2">
                  {report.top_agents_by_risk.map((a) => (
                    <div key={a.agent_id} className="flex items-center justify-between p-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                      <span className="text-[#0F172A]" style={{ fontSize: "13px", fontWeight: 500 }}>{a.agent_id}</span>
                      <div className="flex items-center gap-4">
                        <span className="text-[#64748B]" style={{ fontSize: "12px" }}>Avg: <strong>{a.avg_risk}</strong></span>
                        <span className="text-[#EF4444]" style={{ fontSize: "12px", fontWeight: 600 }}>{a.blocks} blocks</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </GlassCard>
        </div>

        <GlassCard accent="amber">
          <div className="flex items-center gap-2 mb-4">
            <div className="w-1 h-5 rounded-full bg-[#F59E0B]" />
            <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Decision Breakdown</h3>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={riskBreakdown} cx="50%" cy="50%" innerRadius={50} outerRadius={80} paddingAngle={4} dataKey="value">
                {riskBreakdown.map((entry, i) => (
                  <Cell key={i} fill={RISK_BREAKDOWN_COLORS[i % RISK_BREAKDOWN_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "white", border: "1px solid #E2E8F0", borderRadius: 12 }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="space-y-2 mt-2">
            {riskBreakdown.map((item, i) => (
              <div key={item.name} className="flex items-center justify-between p-2 rounded-lg" style={{ backgroundColor: `${RISK_BREAKDOWN_COLORS[i % RISK_BREAKDOWN_COLORS.length]}10` }}>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded" style={{ backgroundColor: RISK_BREAKDOWN_COLORS[i % RISK_BREAKDOWN_COLORS.length] }} />
                  <span className="text-[#0F172A]" style={{ fontSize: "12px", fontWeight: 600 }}>{item.name}</span>
                </div>
                <span style={{ fontSize: "12px", fontWeight: 700, color: RISK_BREAKDOWN_COLORS[i % RISK_BREAKDOWN_COLORS.length] }}>
                  {item.value}
                </span>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Recommendation */}
      {report?.recommendation && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          {roiData.length > 0 && (
            <GlassCard accent="indigo">
              <div className="flex items-center gap-2 mb-4">
                <div className="w-1 h-5 rounded-full bg-[#4F46E5]" />
                <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Block Events by Agent</h3>
              </div>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={roiData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
                  <XAxis type="number" tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="category" tick={{ fill: "#64748B", fontSize: 11 }} axisLine={false} tickLine={false} width={120} />
                  <Tooltip contentStyle={{ background: "white", border: "1px solid #C7D2FE", borderRadius: 12 }} />
                  <Bar dataKey="value" fill="#4F46E5" radius={[0, 8, 8, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </GlassCard>
          )}

          <GlassCard glass>
            <div className="flex items-center gap-2 mb-5">
              <div className="w-1 h-5 rounded-full bg-[#4F46E5]" />
              <h3 className="text-[#0F172A]" style={{ fontSize: "16px", fontWeight: 600 }}>Executive Summary</h3>
            </div>
            <div className="space-y-4">
              <div className="p-4 rounded-xl bg-[#10B981] text-white">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingDown className="w-4 h-4" />
                  <span style={{ fontSize: "14px", fontWeight: 700 }}>Governance Status</span>
                </div>
                <p style={{ fontSize: "13px", opacity: 0.9 }}>
                  {report.total_requests} total agent interactions evaluated. {report.allowed_actions} allowed, {report.blocked_actions} blocked.
                </p>
              </div>
              <div className="p-4 rounded-xl bg-[#4F46E5] text-white">
                <div className="flex items-center gap-2 mb-2">
                  <ShieldCheck className="w-4 h-4" />
                  <span style={{ fontSize: "14px", fontWeight: 700 }}>Risk Mitigation</span>
                </div>
                <p style={{ fontSize: "13px", opacity: 0.9 }}>
                  Estimated loss prevented through governance enforcement: {report.estimated_loss_prevented}
                </p>
              </div>
              <div className={`p-4 rounded-xl text-white ${report.high_risk_percentage > 20 ? "bg-[#EF4444]" : "bg-[#10B981]"}`}>
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="w-4 h-4" />
                  <span style={{ fontSize: "14px", fontWeight: 700 }}>Recommendation</span>
                </div>
                <p style={{ fontSize: "13px", opacity: 0.9 }}>{report.recommendation}</p>
              </div>
            </div>
          </GlassCard>
        </div>
      )}
    </div>
  );
}
