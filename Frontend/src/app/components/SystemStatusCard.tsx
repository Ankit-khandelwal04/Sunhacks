import { useEffect, useState } from "react";
import { GlassCard, StatusBadge } from "./GlassCard";
import {
  Activity, CheckCircle2, AlertCircle, XCircle, 
  Server, Database, Cpu, Zap, TrendingUp
} from "lucide-react";
import { systemApi, type SystemStatus } from "@/lib/api";

export function SystemStatusCard() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function loadStatus() {
    try {
      const data = await systemApi.status();
      setStatus(data);
      setError(null);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load system status");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadStatus();
    // Auto-refresh every 15 seconds
    const interval = setInterval(loadStatus, 15000);
    return () => clearInterval(interval);
  }, []);

  // Format currency
  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0,
    }).format(amount);
  };

  // Service icons
  const serviceIcons: Record<string, React.ReactNode> = {
    api: <Server className="w-4 h-4" />,
    risk_engine: <Cpu className="w-4 h-4" />,
    agent_pipeline: <Zap className="w-4 h-4" />,
    database: <Database className="w-4 h-4" />,
    ollama: <Activity className="w-4 h-4" />,
  };

  // Service labels
  const serviceLabels: Record<string, string> = {
    api: "API Server",
    risk_engine: "Risk Engine",
    agent_pipeline: "Agent Pipeline",
    database: "Database",
    ollama: "Ollama LLM",
  };

  // Status colors
  const statusColors = {
    healthy: {
      bg: "bg-[#F0FDF4]",
      border: "border-[#BBF7D0]",
      text: "text-[#0F172A]",
      subtext: "text-[#1E293B]",
      icon: <CheckCircle2 className="w-5 h-5 text-[#10B981]" />,
    },
    degraded: {
      bg: "bg-[#FFFBEB]",
      border: "border-[#FDE68A]",
      text: "text-[#0F172A]",
      subtext: "text-[#1E293B]",
      icon: <AlertCircle className="w-5 h-5 text-[#F59E0B]" />,
    },
    down: {
      bg: "bg-[#FEF2F2]",
      border: "border-[#FECACA]",
      text: "text-[#0F172A]",
      subtext: "text-[#1E293B]",
      icon: <XCircle className="w-5 h-5 text-[#EF4444]" />,
    },
  };

  const currentStatus = status?.status ?? 'down';
  const colors = statusColors[currentStatus];

  if (loading) {
    return (
      <div className="space-y-4">
        {/* Loading skeleton */}
        <div className="h-24 rounded-2xl bg-gradient-to-r from-[#F8FAFC] to-[#F1F5F9] animate-pulse" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="h-32 rounded-2xl bg-gradient-to-r from-[#F8FAFC] to-[#F1F5F9] animate-pulse" />
          <div className="h-32 rounded-2xl bg-gradient-to-r from-[#F8FAFC] to-[#F1F5F9] animate-pulse" />
          <div className="h-32 rounded-2xl bg-gradient-to-r from-[#F8FAFC] to-[#F1F5F9] animate-pulse" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <GlassCard accent="red">
        <div className="flex items-center gap-3">
          <XCircle className="w-5 h-5 text-[#EF4444]" />
          <div>
            <p className="text-[#0F172A]" style={{ fontSize: "14px", fontWeight: 600 }}>
              System Status Unavailable
            </p>
            <p className="text-[#64748B]" style={{ fontSize: "12px" }}>
              {error}
            </p>
          </div>
        </div>
      </GlassCard>
    );
  }

  return (
    <div className="space-y-4">
      {/* Status Banner */}
      <GlassCard className={`${colors.bg} border-2 ${colors.border}`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            {colors.icon}
            <div>
              <h3 className={`${colors.text}`} style={{ fontSize: "18px", fontWeight: 700 }}>
                System {currentStatus === 'healthy' ? 'Healthy' : currentStatus === 'degraded' ? 'Degraded' : 'Down'}
              </h3>
              <p className={`${colors.subtext}`} style={{ fontSize: "13px", fontWeight: 500 }}>
                {status?.uptime_info.healthy_services_count ?? 0} of {status?.uptime_info.all_services_count ?? 0} services active
                {currentStatus === 'healthy' && ' • Risk Engine Running'}
              </p>
            </div>
          </div>
          
          {/* Service Status Pills */}
          <div className="flex items-center gap-2">
            {status && Object.entries(status.services).map(([key, isHealthy]) => (
              <div
                key={key}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg ${
                  isHealthy 
                    ? 'bg-[#F0FDF4] border border-[#BBF7D0]' 
                    : 'bg-[#FEF2F2] border border-[#FECACA]'
                }`}
                title={serviceLabels[key]}
              >
                <div className={isHealthy ? 'text-[#10B981]' : 'text-[#EF4444]'}>
                  {serviceIcons[key]}
                </div>
                <span 
                  className={isHealthy ? 'text-[#0F172A]' : 'text-[#0F172A]'} 
                  style={{ fontSize: "11px", fontWeight: 600 }}
                >
                  {serviceLabels[key]}
                </span>
              </div>
            ))}
          </div>
        </div>
      </GlassCard>

      {/* Live Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Total Evaluations */}
        <div className="p-6 rounded-2xl bg-[#EEF2FF] border border-[#C7D2FE] shadow-sm">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[#1E293B]" style={{ fontSize: "13px", fontWeight: 500 }}>
                Total Evaluations
              </p>
              <p className="text-[#0F172A] mt-2" style={{ fontSize: "36px", fontWeight: 700 }}>
                {status?.metrics.total_evaluations.toLocaleString() ?? 0}
              </p>
              <div className="flex items-center gap-1 mt-2">
                <Activity className="w-3.5 h-3.5 text-[#4F46E5]" />
                <span className="text-[#1E293B]" style={{ fontSize: "12px", fontWeight: 600 }}>
                  Live from audit
                </span>
              </div>
            </div>
            <div className="w-12 h-12 rounded-xl bg-[#4F46E5] flex items-center justify-center shadow-lg shadow-[#4F46E5]/25">
              <Activity className="w-6 h-6 text-white" />
            </div>
          </div>
        </div>

        {/* Blocks Prevented */}
        <div className="p-6 rounded-2xl bg-[#FEF2F2] border border-[#FECACA] shadow-sm">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[#1E293B]" style={{ fontSize: "13px", fontWeight: 500 }}>
                Blocks Prevented
              </p>
              <p className="text-[#0F172A] mt-2" style={{ fontSize: "36px", fontWeight: 700 }}>
                {status?.metrics.blocks_prevented.toLocaleString() ?? 0}
              </p>
              <div className="flex items-center gap-1 mt-2">
                <CheckCircle2 className="w-3.5 h-3.5 text-[#EF4444]" />
                <span className="text-[#1E293B]" style={{ fontSize: "12px", fontWeight: 600 }}>
                  High-risk actions
                </span>
              </div>
            </div>
            <div className="w-12 h-12 rounded-xl bg-[#EF4444] flex items-center justify-center shadow-lg shadow-[#EF4444]/25">
              <CheckCircle2 className="w-6 h-6 text-white" />
            </div>
          </div>
        </div>

        {/* Money Saved */}
        <div className="p-6 rounded-2xl bg-[#F0FDF4] border border-[#BBF7D0] shadow-sm">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[#1E293B]" style={{ fontSize: "13px", fontWeight: 500 }}>
                Money Saved
              </p>
              <p className="text-[#0F172A] mt-2" style={{ fontSize: "36px", fontWeight: 700 }}>
                {formatCurrency(status?.metrics.money_saved_inr ?? 0)}
              </p>
              <div className="flex items-center gap-1 mt-2">
                <TrendingUp className="w-3.5 h-3.5 text-[#10B981]" />
                <span className="text-[#1E293B]" style={{ fontSize: "12px", fontWeight: 600 }}>
                  ₹69,444 per block
                </span>
              </div>
            </div>
            <div className="w-12 h-12 rounded-xl bg-[#10B981] flex items-center justify-center shadow-lg shadow-[#10B981]/25">
              <TrendingUp className="w-6 h-6 text-white" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
