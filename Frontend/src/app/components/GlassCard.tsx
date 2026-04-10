import { ReactNode } from "react";

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  glass?: boolean;
  accent?: "indigo" | "emerald" | "amber" | "red" | "slate" | "none";
}

const accentColors: Record<string, string> = {
  indigo: "border-t-[3px] border-t-[#4F46E5]",
  emerald: "border-t-[3px] border-t-[#10B981]",
  amber: "border-t-[3px] border-t-[#F59E0B]",
  red: "border-t-[3px] border-t-[#EF4444]",
  slate: "border-t-[3px] border-t-[#64748B]",
  none: "",
};

export function GlassCard({ children, className = "", glass = false, accent = "none" }: GlassCardProps) {
  return (
    <div
      className={`rounded-2xl border border-[#E2E8F0] p-6 transition-all duration-200 hover:shadow-lg hover:shadow-[#0F172A]/[0.04] ${accentColors[accent]} ${
        glass
          ? "bg-white/60 backdrop-blur-[10px] shadow-sm"
          : "bg-white shadow-sm"
      } ${className}`}
    >
      {children}
    </div>
  );
}

export function StatusBadge({ status, label }: { status: "success" | "warning" | "danger" | "info"; label: string }) {
  const colors = {
    success: "bg-[#10B981] text-white",
    warning: "bg-[#F59E0B] text-white",
    danger: "bg-[#EF4444] text-white",
    info: "bg-[#4F46E5] text-white",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-lg ${colors[status]}`} style={{ fontSize: '11px', fontWeight: 600 }}>
      {label}
    </span>
  );
}

export function SoftBadge({ status, label }: { status: "success" | "warning" | "danger" | "info"; label: string }) {
  const colors = {
    success: "bg-[#ECFDF5] text-[#059669] border border-[#A7F3D0]",
    warning: "bg-[#FFFBEB] text-[#D97706] border border-[#FDE68A]",
    danger: "bg-[#FEF2F2] text-[#DC2626] border border-[#FECACA]",
    info: "bg-[#EEF2FF] text-[#4F46E5] border border-[#C7D2FE]",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-lg ${colors[status]}`} style={{ fontSize: '11px', fontWeight: 600 }}>
      {label}
    </span>
  );
}
