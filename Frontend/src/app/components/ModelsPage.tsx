import { useState } from "react";
import { GlassCard, SoftBadge } from "./GlassCard";
import { Search, Filter, X, Calendar, ChevronRight, Box, Cpu, Brain, BarChart3 } from "lucide-react";

interface Model {
  id: string;
  name: string;
  type: string;
  healthScore: number;
  biasLevel: "low" | "medium" | "high";
  lastAudit: string;
  status: "active" | "review" | "deprecated";
  version: string;
  owner: string;
  description: string;
  color: string;
  metrics: { accuracy: number; fairness: number; robustness: number; transparency: number };
}

const models: Model[] = [
  { id: "1", name: "Fraud Detection v3.1", type: "Classification", healthScore: 94, biasLevel: "low", lastAudit: "2026-04-02", status: "active", version: "3.1.0", owner: "Risk Team", color: "#4F46E5", description: "Real-time transaction fraud detection using ensemble methods.", metrics: { accuracy: 96, fairness: 91, robustness: 88, transparency: 85 } },
  { id: "2", name: "Hiring Screener v2.3", type: "NLP", healthScore: 67, biasLevel: "high", lastAudit: "2026-03-15", status: "review", version: "2.3.1", owner: "HR Analytics", color: "#EF4444", description: "Resume screening and candidate ranking model.", metrics: { accuracy: 82, fairness: 58, robustness: 74, transparency: 70 } },
  { id: "3", name: "Credit Risk Model", type: "Regression", healthScore: 88, biasLevel: "medium", lastAudit: "2026-03-28", status: "active", version: "4.0.2", owner: "Finance", color: "#F59E0B", description: "Customer credit scoring for loan approval decisions.", metrics: { accuracy: 91, fairness: 79, robustness: 86, transparency: 82 } },
  { id: "4", name: "Customer Churn Predictor", type: "Classification", healthScore: 91, biasLevel: "low", lastAudit: "2026-04-05", status: "active", version: "1.8.0", owner: "Marketing", color: "#10B981", description: "Predicts customer churn probability for retention campaigns.", metrics: { accuracy: 89, fairness: 93, robustness: 87, transparency: 90 } },
  { id: "5", name: "LLM Output Filter", type: "NLP", healthScore: 73, biasLevel: "medium", lastAudit: "2026-03-20", status: "review", version: "1.2.0", owner: "AI Safety", color: "#8B5CF6", description: "Content moderation and safety filter for LLM outputs.", metrics: { accuracy: 85, fairness: 76, robustness: 69, transparency: 78 } },
  { id: "6", name: "Supply Chain Optimizer", type: "Optimization", healthScore: 96, biasLevel: "low", lastAudit: "2026-04-07", status: "active", version: "2.5.1", owner: "Operations", color: "#0EA5E9", description: "Demand forecasting and inventory optimization model.", metrics: { accuracy: 94, fairness: 97, robustness: 92, transparency: 88 } },
];

function HealthRing({ score, color }: { score: number; color: string }) {
  const circumference = 2 * Math.PI * 18;
  const offset = circumference - (score / 100) * circumference;
  return (
    <div className="relative w-12 h-12 flex items-center justify-center">
      <svg className="w-12 h-12 -rotate-90">
        <circle cx="24" cy="24" r="18" fill="none" stroke="#E2E8F0" strokeWidth="3" />
        <circle cx="24" cy="24" r="18" fill="none" stroke={color} strokeWidth="3" strokeDasharray={circumference} strokeDashoffset={offset} strokeLinecap="round" />
      </svg>
      <span className="absolute text-[#0F172A]" style={{ fontSize: '11px', fontWeight: 700 }}>{score}</span>
    </div>
  );
}

function MetricBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div>
      <div className="flex justify-between mb-1.5">
        <span className="text-[#64748B]" style={{ fontSize: '12px', fontWeight: 500 }}>{label}</span>
        <span style={{ fontSize: '12px', fontWeight: 700, color }}>{value}%</span>
      </div>
      <div className="w-full bg-[#F1F5F9] rounded-full h-2">
        <div className="h-2 rounded-full transition-all duration-500" style={{ width: `${value}%`, backgroundColor: color }} />
      </div>
    </div>
  );
}

const typeIcons: Record<string, typeof Box> = { Classification: BarChart3, NLP: Brain, Regression: Cpu, Optimization: Box };

export function ModelsPage() {
  const [selected, setSelected] = useState<Model | null>(null);
  const [search, setSearch] = useState("");

  const filtered = models.filter((m) => m.name.toLowerCase().includes(search.toLowerCase()));

  return (
    <div className="flex gap-6 h-full">
      <div className={`flex-1 space-y-4 transition-all duration-300 ${selected ? "xl:max-w-[58%]" : ""}`}>
        {/* Summary Bar */}
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[#4F46E5] text-white">
            <span style={{ fontSize: '13px', fontWeight: 600 }}>{models.filter(m => m.status === "active").length} Active</span>
          </div>
          <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[#F59E0B] text-white">
            <span style={{ fontSize: '13px', fontWeight: 600 }}>{models.filter(m => m.status === "review").length} In Review</span>
          </div>
          <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[#10B981] text-white">
            <span style={{ fontSize: '13px', fontWeight: 600 }}>{models.filter(m => m.biasLevel === "low").length} Low Bias</span>
          </div>
          <div className="flex-1" />
          <div className="flex items-center gap-2 px-3 py-2 rounded-xl bg-white border border-[#E2E8F0]" style={{ maxWidth: 300 }}>
            <Search className="w-4 h-4 text-[#94A3B8]" />
            <input type="text" placeholder="Search models..." className="bg-transparent border-none outline-none text-[#0F172A] placeholder-[#94A3B8] w-full" style={{ fontSize: '13px' }} value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <button className="flex items-center gap-2 px-4 py-2 rounded-xl bg-white border border-[#E2E8F0] text-[#64748B] hover:border-[#4F46E5] hover:text-[#4F46E5] transition-colors">
            <Filter className="w-4 h-4" />
            <span style={{ fontSize: '13px', fontWeight: 500 }}>Filter</span>
          </button>
        </div>

        {/* Model Cards */}
        <div className="space-y-3">
          {filtered.map((model) => {
            const Icon = typeIcons[model.type] || Box;
            return (
              <div
                key={model.id}
                onClick={() => setSelected(model)}
                className={`bg-white rounded-2xl border p-4 cursor-pointer transition-all duration-200 hover:shadow-lg hover:shadow-[#0F172A]/[0.04] ${
                  selected?.id === model.id ? "border-[#4F46E5] shadow-lg shadow-[#4F46E5]/10 ring-1 ring-[#4F46E5]/10" : "border-[#E2E8F0]"
                }`}
                style={{ borderLeft: `4px solid ${model.color}` }}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ backgroundColor: `${model.color}15` }}>
                      <Icon className="w-5 h-5" style={{ color: model.color }} />
                    </div>
                    <div>
                      <h4 className="text-[#0F172A]" style={{ fontSize: '15px', fontWeight: 600 }}>{model.name}</h4>
                      <p className="text-[#94A3B8]" style={{ fontSize: '12px' }}>{model.type} &middot; {model.version} &middot; {model.owner}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <HealthRing score={model.healthScore} color={model.color} />
                    <SoftBadge
                      status={model.biasLevel === "low" ? "success" : model.biasLevel === "medium" ? "warning" : "danger"}
                      label={`Bias: ${model.biasLevel}`}
                    />
                    <div className="flex items-center gap-1 text-[#94A3B8]">
                      <Calendar className="w-3.5 h-3.5" />
                      <span style={{ fontSize: '12px' }}>{model.lastAudit}</span>
                    </div>
                    <ChevronRight className="w-4 h-4 text-[#CBD5E1]" />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Detail Panel */}
      {selected && (
        <div className="hidden xl:block w-[42%] sticky top-20">
          <GlassCard glass>
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ backgroundColor: selected.color }}>
                  <Box className="w-5 h-5 text-white" />
                </div>
                <div>
                  <h3 className="text-[#0F172A]" style={{ fontSize: '18px', fontWeight: 600 }}>{selected.name}</h3>
                  <p className="text-[#94A3B8]" style={{ fontSize: '12px' }}>{selected.type} &middot; {selected.version}</p>
                </div>
              </div>
              <button onClick={() => setSelected(null)} className="p-1.5 rounded-lg hover:bg-[#F1F5F9] transition-colors">
                <X className="w-4 h-4 text-[#94A3B8]" />
              </button>
            </div>

            <p className="text-[#64748B] mb-5 mt-3" style={{ fontSize: '13px' }}>{selected.description}</p>

            <div className="grid grid-cols-2 gap-3 mb-6">
              <div className="p-3 rounded-xl bg-[#EEF2FF] border border-[#C7D2FE]">
                <p className="text-[#4F46E5]" style={{ fontSize: '11px', fontWeight: 600 }}>Owner</p>
                <p className="text-[#1E1B4B] mt-0.5" style={{ fontSize: '14px', fontWeight: 600 }}>{selected.owner}</p>
              </div>
              <div className="p-3 rounded-xl" style={{ backgroundColor: `${selected.status === "active" ? "#10B981" : "#F59E0B"}10`, border: `1px solid ${selected.status === "active" ? "#10B981" : "#F59E0B"}30` }}>
                <p style={{ fontSize: '11px', fontWeight: 600, color: selected.status === "active" ? "#10B981" : "#F59E0B" }}>Status</p>
                <p className="text-[#0F172A] mt-0.5 capitalize" style={{ fontSize: '14px', fontWeight: 600 }}>{selected.status}</p>
              </div>
              <div className="p-3 rounded-xl" style={{ backgroundColor: `${selected.healthScore >= 85 ? "#10B981" : selected.healthScore >= 70 ? "#F59E0B" : "#EF4444"}10` }}>
                <p className="text-[#64748B]" style={{ fontSize: '11px', fontWeight: 600 }}>Health Score</p>
                <p className="mt-0.5" style={{ fontSize: '22px', fontWeight: 700, color: selected.healthScore >= 85 ? "#10B981" : selected.healthScore >= 70 ? "#F59E0B" : "#EF4444" }}>{selected.healthScore}</p>
              </div>
              <div className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                <p className="text-[#64748B]" style={{ fontSize: '11px', fontWeight: 600 }}>Last Audit</p>
                <p className="text-[#0F172A] mt-0.5" style={{ fontSize: '14px', fontWeight: 600 }}>{selected.lastAudit}</p>
              </div>
            </div>

            <div className="flex items-center gap-2 mb-4">
              <div className="w-1 h-5 rounded-full" style={{ backgroundColor: selected.color }} />
              <h4 className="text-[#0F172A]" style={{ fontSize: '14px', fontWeight: 600 }}>Governance Metrics</h4>
            </div>
            <div className="space-y-3.5">
              <MetricBar label="Accuracy" value={selected.metrics.accuracy} color={selected.metrics.accuracy >= 85 ? "#10B981" : selected.metrics.accuracy >= 70 ? "#F59E0B" : "#EF4444"} />
              <MetricBar label="Fairness" value={selected.metrics.fairness} color={selected.metrics.fairness >= 85 ? "#10B981" : selected.metrics.fairness >= 70 ? "#F59E0B" : "#EF4444"} />
              <MetricBar label="Robustness" value={selected.metrics.robustness} color={selected.metrics.robustness >= 85 ? "#10B981" : selected.metrics.robustness >= 70 ? "#F59E0B" : "#EF4444"} />
              <MetricBar label="Transparency" value={selected.metrics.transparency} color={selected.metrics.transparency >= 85 ? "#10B981" : selected.metrics.transparency >= 70 ? "#F59E0B" : "#EF4444"} />
            </div>

            <div className="flex gap-3 mt-6">
              <button className="flex-1 px-4 py-2.5 bg-[#4F46E5] text-white rounded-xl hover:bg-[#4338CA] transition-colors shadow-lg shadow-[#4F46E5]/25" style={{ fontSize: '14px', fontWeight: 500 }}>
                View Full Report
              </button>
              <button className="px-4 py-2.5 bg-white text-[#4F46E5] rounded-xl border border-[#C7D2FE] hover:bg-[#EEF2FF] transition-colors" style={{ fontSize: '14px', fontWeight: 500 }}>
                Audit
              </button>
            </div>
          </GlassCard>
        </div>
      )}
    </div>
  );
}
