import { Outlet, useLocation } from "react-router";
import { Sidebar } from "./Sidebar";
import { Navbar } from "./Navbar";

const pageTitles: Record<string, string> = {
  "/": "Dashboard Overview",
  "/models": "Model Governance",
  "/risks": "Risk Analysis",
  "/audit": "Audit & Compliance",
  "/ceo-report": "CEO Report",
  "/settings": "Settings",
};

export function Layout() {
  const location = useLocation();
  const title = pageTitles[location.pathname] || "AI Govern";

  return (
    <div className="min-h-screen bg-[#F8FAFC]" style={{ fontFamily: "'Inter', sans-serif" }}>
      <Sidebar />
      <div className="ml-[260px]">
        <Navbar title={title} />
        <main className="p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
