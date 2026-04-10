import { NavLink } from "react-router";
import {
  LayoutDashboard, Box, AlertTriangle, ClipboardCheck, BarChart3,
  Settings, Shield, Zap, Play, BookLock,
  // v4 new icons
  Bell, Search, TrendingUp, Lock, DollarSign,
} from "lucide-react";

const navItems = [
  { to: "/",           icon: LayoutDashboard, label: "Dashboard" },
  { to: "/models",     icon: Box,             label: "Model Governance" },
  { to: "/risks",      icon: AlertTriangle,   label: "Risk Analysis" },
  { to: "/audit",      icon: ClipboardCheck,  label: "Audit & Compliance" },
  { to: "/ceo-report", icon: BarChart3,       label: "CEO Report" },
  { to: "/simulate",   icon: Play,            label: "Simulation" },
  { to: "/policies",   icon: BookLock,        label: "Policies" },
];

const v4NavItems = [
  { to: "/alerts",     icon: Bell,          label: "Alert Center" },
  { to: "/rca",        icon: Search,        label: "Root Cause Analysis" },
  { to: "/predict",    icon: TrendingUp,    label: "Risk Predictions" },
  { to: "/iam",        icon: Lock,          label: "Agent IAM" },
  { to: "/cost",       icon: DollarSign,    label: "Cost Analytics" },
];

export function Sidebar() {
  return (
    <aside className="fixed left-0 top-0 bottom-0 w-[260px] bg-[#1E1B4B] flex flex-col z-50">
      {/* Logo */}
      <div className="flex items-center gap-3 px-6 h-16 border-b border-[#312E81]">
        <div className="w-8 h-8 rounded-lg bg-[#4F46E5] flex items-center justify-center">
          <Shield className="w-4 h-4 text-white" />
        </div>
        <div>
          <span className="text-white tracking-tight" style={{ fontWeight: 700, fontSize: "18px" }}>AI Govern</span>
          <span className="ml-2 px-1.5 py-0.5 rounded bg-[#4F46E5] text-white" style={{ fontSize: "9px", fontWeight: 700 }}>v4.0</span>
        </div>
      </div>

      {/* Main nav */}
      <div className="px-6 pt-5 pb-2">
        <span className="text-[#818CF8] uppercase tracking-wider" style={{ fontSize: "10px", fontWeight: 600 }}>Platform</span>
      </div>

      <nav className="flex-1 px-3 py-1 space-y-1 overflow-y-auto">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-150 ${
                isActive
                  ? "bg-[#4F46E5] text-white shadow-lg shadow-[#4F46E5]/25"
                  : "text-[#A5B4FC] hover:bg-[#312E81] hover:text-white"
              }`
            }
          >
            <item.icon className="w-[18px] h-[18px]" />
            <span style={{ fontSize: "14px", fontWeight: 500 }}>{item.label}</span>
          </NavLink>
        ))}

        {/* v4 section */}
        <div className="px-3 pt-4 pb-2">
          <span className="text-[#f9ca24] uppercase tracking-wider" style={{ fontSize: "10px", fontWeight: 700 }}>⚡ v4 Safety Suite</span>
        </div>

        {v4NavItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-150 ${
                isActive
                  ? "bg-gradient-to-r from-[#f9ca24]/20 to-[#f0932b]/20 text-[#f9ca24] shadow-lg border border-[#f9ca24]/25"
                  : "text-[#A5B4FC] hover:bg-[#312E81] hover:text-white"
              }`
            }
          >
            <item.icon className="w-[18px] h-[18px]" />
            <span style={{ fontSize: "14px", fontWeight: 500 }}>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Status Card */}
      <div className="px-3 pb-3">
        <div className="p-4 rounded-xl bg-[#312E81] border border-[#4338CA]">
          <div className="flex items-center gap-2 mb-2">
            <Zap className="w-4 h-4 text-[#FBBF24]" />
            <span className="text-white" style={{ fontSize: "13px", fontWeight: 600 }}>AI Safety v4.0</span>
          </div>
          <p className="text-[#A5B4FC]" style={{ fontSize: "11px" }}>
            8 safety features active<br />Kill switch · IAM · Injection Detection
          </p>
          <div className="flex items-center gap-1.5 mt-2">
            <div className="w-2 h-2 rounded-full bg-[#10B981] animate-pulse" />
            <span className="text-[#6EE7B7]" style={{ fontSize: "10px", fontWeight: 600 }}>Backend connected</span>
          </div>
        </div>
      </div>

      {/* Settings */}
      <div className="px-3 pb-4 border-t border-[#312E81] pt-3">
        <NavLink
          to="/settings"
          className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-[#A5B4FC] hover:bg-[#312E81] hover:text-white transition-all duration-150"
        >
          <Settings className="w-[18px] h-[18px]" />
          <span style={{ fontSize: "14px", fontWeight: 500 }}>Settings</span>
        </NavLink>
      </div>
    </aside>
  );
}
