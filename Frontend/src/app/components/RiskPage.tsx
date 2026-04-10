import { GlassCard, SoftBadge } from "./GlassCard";
import { AlertTriangle, Info, TrendingDown, Shield, Zap } from "lucide-react";
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  Radar,
  BarChart,
  Bar,
} from "recharts";

const heatmapData = [
  { x: 20, y: 85, z: 120, name: "Hiring Screener", risk: "high" },
  { x: 45, y: 60, z: 80, name: "LLM Filter", risk: "medium" },
  { x: 70, y: 30, z: 100, name: "Fraud Detection", risk: "low" },
  { x: 35, y: 70, z: 90, name: "Credit Risk", risk: "medium" },
  { x: 80, y: 20, z: 110, name: "Churn Predictor", risk: "low" },
  { x: 55, y: 50, z: 70, name: "Supply Chain", risk: "low" },
  { x: 25, y: 75, z: 85, name: "Sentiment Analyzer", risk: "high" },
];

const radarData = [
  { metric: "Bias", value: 72 },
  { metric: "Drift", value: 58 },
  { metric: "Fairness", value: 85 },
  { metric: "Privacy", value: 90 },
  { metric: "Robustness", value: 65 },
  { metric: "Explainability", value: 78 },
];

const confidenceData = [
  { model: "Fraud Det.", confidence: 94 },
  { model: "Hiring", confidence: 62 },
  { model: "Credit", confidence: 81 },
  { model: "Churn", confidence: 89 },
  { model: "LLM Filter", confidence: 71 },
  { model: "Supply", confidence: 96 },
];

const riskExplanations = [
  { id: 1, model: "Hiring Screener v2.3", reason: "Gender bias detected in resume screening — female candidates scored 18% lower on average.", factor: "Training data imbalance", severity: "high" as const, impact: "Critical" },
  { id: 2, model: "LLM Output Filter", reason: "Model drift detected — false positive rate increased from 2.1% to 5.8% over 30 days.", factor: "Distribution shift", severity: "medium" as const, impact: "Moderate" },
  { id: 3, model: "Credit Risk Model", reason: "Age-correlated risk scoring pattern identified in loan approval predictions.", factor: "Protected attribute correlation", severity: "medium" as const, impact: "Moderate" },
];

const RISK_COLORS: Record<string, string> = { high: "#EF4444", medium: "#F59E0B", low: "#10B981" };
const severityBg: Record<string, string> = { high: "border-l-[4px] border-l-[#EF4444] bg-[#FEF2F2]", medium: "border-l-[4px] border-l-[#F59E0B] bg-[#FFFBEB]" };

export function RiskPage() {
  return (
    <div className="space-y-6">
      {/* Risk Summary Bar */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#EF4444] text-white">
          <AlertTriangle className="w-4 h-4" />
          <span style={{ fontSize: '13px', fontWeight: 600 }}>2 High Risk</span>
        </div>
        <div className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#F59E0B] text-white">
          <Shield className="w-4 h-4" />
          <span style={{ fontSize: '13px', fontWeight: 600 }}>2 Medium Risk</span>
        </div>
        <div className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#10B981] text-white">
          <Zap className="w-4 h-4" />
          <span style={{ fontSize: '13px', fontWeight: 600 }}>3 Low Risk</span>
        </div>
      </div>

      {/* Top Row */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2">
          <GlassCard accent="red">
            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center gap-2">
                <div className="w-1 h-5 rounded-full bg-[#EF4444]" />
                <h3 className="text-[#0F172A]" style={{ fontSize: '16px', fontWeight: 600 }}>Risk Heatmap</h3>
              </div>
              <div className="flex items-center gap-4">
                {(["high", "medium", "low"] as const).map((r) => (
                  <div key={r} className="flex items-center gap-1.5 px-2 py-1 rounded-md" style={{ backgroundColor: `${RISK_COLORS[r]}15` }}>
                    <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: RISK_COLORS[r] }} />
                    <span className="capitalize" style={{ fontSize: '11px', fontWeight: 600, color: RISK_COLORS[r] }}>{r}</span>
                  </div>
                ))}
              </div>
            </div>
            <ResponsiveContainer width="100%" height={280}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" dataKey="x" name="Explainability" tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} label={{ value: "Explainability Score", position: "insideBottom", offset: -5, fill: "#94A3B8", fontSize: 11 }} />
                <YAxis type="number" dataKey="y" name="Risk Score" tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} label={{ value: "Risk Score", angle: -90, position: "insideLeft", fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip cursor={{ strokeDasharray: "3 3" }} contentStyle={{ background: "white", border: "1px solid #E2E8F0", borderRadius: 12 }} />
                <Scatter data={heatmapData} nameKey="name">
                  {heatmapData.map((entry, i) => (
                    <Cell key={i} fill={RISK_COLORS[entry.risk]} fillOpacity={0.8} r={entry.z / 8} />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </GlassCard>
        </div>

        <GlassCard glass accent="indigo">
          <div className="flex items-center gap-2 mb-4">
            <div className="w-1 h-5 rounded-full bg-[#4F46E5]" />
            <h3 className="text-[#0F172A]" style={{ fontSize: '16px', fontWeight: 600 }}>Risk Dimensions</h3>
          </div>
          <ResponsiveContainer width="100%" height={280}>
            <RadarChart data={radarData} outerRadius="70%">
              <PolarGrid stroke="#E2E8F0" />
              <PolarAngleAxis dataKey="metric" tick={{ fill: "#4F46E5", fontSize: 11, fontWeight: 600 }} />
              <Radar dataKey="value" stroke="#4F46E5" fill="#4F46E5" fillOpacity={0.2} strokeWidth={2.5} />
            </RadarChart>
          </ResponsiveContainer>
        </GlassCard>
      </div>

      {/* Explainability Panel */}
      <GlassCard accent="amber">
        <div className="flex items-center gap-2 mb-5">
          <div className="w-8 h-8 rounded-lg bg-[#4F46E5] flex items-center justify-center">
            <Info className="w-4 h-4 text-white" />
          </div>
          <div>
            <h3 className="text-[#0F172A]" style={{ fontSize: '16px', fontWeight: 600 }}>Risk Explainability</h3>
            <p className="text-[#94A3B8]" style={{ fontSize: '12px' }}>AI-powered analysis of flagged risks</p>
          </div>
        </div>
        <div className="space-y-3">
          {riskExplanations.map((item) => (
            <div key={item.id} className={`p-4 rounded-xl ${severityBg[item.severity]} transition-all hover:shadow-sm`}>
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                  <AlertTriangle className={`w-4 h-4 ${item.severity === "high" ? "text-[#EF4444]" : "text-[#F59E0B]"}`} />
                  <span className="text-[#0F172A]" style={{ fontSize: '14px', fontWeight: 600 }}>{item.model}</span>
                  <span className="px-2 py-0.5 rounded text-white" style={{ fontSize: '10px', fontWeight: 700, backgroundColor: item.severity === "high" ? "#EF4444" : "#F59E0B" }}>{item.impact}</span>
                </div>
                <SoftBadge status={item.severity === "high" ? "danger" : "warning"} label={item.severity} />
              </div>
              <p className="text-[#475569] mb-2" style={{ fontSize: '13px' }}>{item.reason}</p>
              <div className="flex items-center gap-1.5">
                <TrendingDown className="w-3.5 h-3.5 text-[#64748B]" />
                <span className="text-[#64748B]" style={{ fontSize: '12px', fontWeight: 500 }}>Contributing factor: <span className="text-[#0F172A]" style={{ fontWeight: 600 }}>{item.factor}</span></span>
              </div>
            </div>
          ))}
        </div>
      </GlassCard>

      {/* Confidence Scores */}
      <GlassCard accent="emerald">
        <div className="flex items-center gap-2 mb-4">
          <div className="w-1 h-5 rounded-full bg-[#10B981]" />
          <h3 className="text-[#0F172A]" style={{ fontSize: '16px', fontWeight: 600 }}>Model Confidence Scores</h3>
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={confidenceData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
            <XAxis type="number" domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey="model" tick={{ fill: "#64748B", fontSize: 12, fontWeight: 500 }} axisLine={false} tickLine={false} width={80} />
            <Tooltip contentStyle={{ background: "white", border: "1px solid #E2E8F0", borderRadius: 12 }} />
            <Bar dataKey="confidence" radius={[0, 8, 8, 0]}>
              {confidenceData.map((entry, i) => (
                <Cell key={i} fill={entry.confidence >= 85 ? "#10B981" : entry.confidence >= 70 ? "#F59E0B" : "#EF4444"} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </GlassCard>
    </div>
  );
}
