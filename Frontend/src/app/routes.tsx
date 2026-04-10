import { createBrowserRouter } from "react-router";
import { Layout } from "./components/Layout";
import { DashboardPage } from "./components/DashboardPage";
import { ModelsPage } from "./components/ModelsPage";
import { RiskPage } from "./components/RiskPage";
import { AuditPage } from "./components/AuditPage";
import { CeoReportPage } from "./components/CeoReportPage";
import { SimulatePage } from "./components/SimulatePage";
import { PoliciesPage } from "./components/PoliciesPage";
// v4 new pages
import AlertsPage from "./components/AlertsPage";
import RcaPage from "./components/RcaPage";
import PredictPage from "./components/PredictPage";
import IamPage from "./components/IamPage";
import CostPage from "./components/CostPage";

export const router = createBrowserRouter([
  {
    path: "/",
    Component: Layout,
    children: [
      { index: true,             Component: DashboardPage },
      { path: "models",          Component: ModelsPage },
      { path: "risks",           Component: RiskPage },
      { path: "audit",           Component: AuditPage },
      { path: "ceo-report",      Component: CeoReportPage },
      { path: "simulate",        Component: SimulatePage },
      { path: "policies",        Component: PoliciesPage },
      // v4 new routes
      { path: "alerts",          Component: AlertsPage },
      { path: "rca",             Component: RcaPage },
      { path: "predict",         Component: PredictPage },
      { path: "iam",             Component: IamPage },
      { path: "cost",            Component: CostPage },
      { path: "settings",        Component: () => (
        <div className="flex items-center justify-center h-64 text-[#94A3B8]" style={{ fontSize: "16px" }}>
          Settings page coming soon
        </div>
      )},
    ],
  },
]);
