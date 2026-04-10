# 🛡️ AI Governance & Observability Platform — v4.0

> **Autonomous AI Safety & Governance Platform** — Production-ready, enterprise-grade system for supervising, controlling, and explaining AI agent behaviour in real time.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61dafb?logo=react)](https://react.dev)
[![Tests](https://img.shields.io/badge/Tests-143%2F143%20passing-brightgreen)](#testing)

---

## ⚡ Features

### Core Governance (v2)
- **Hybrid Risk Engine** — 5-factor weighted scoring (keywords, verb analysis, bulk ops, agent trust, policy violations)
- **Explainable AI** — Every decision includes human-readable reasoning & confidence score
- **Kill Switch** — Hard BLOCK enforced when `risk_score > 70`
- **Audit Trail** — Full SQLite audit log with compliance metadata
- **Business Reports** — INR/USD financial impact exposure for executives
- **Trust Scoring** — Per-agent time-decay trust scores with violation amplification

### Enterprise Safety (v3)
- **Policy-as-Code** — Write governance rules in plain English → auto-enforced
- **Compliance Mapping** — GDPR, SOC2, ISO 27001, HIPAA, PCI-DSS auto-tagging
- **Behavior Drift Detection** — Rolling-window statistical deviation detection
- **Multi-Agent Chain Tracking** — Full parent–child agent lineage tracing
- **Risk Timeline** — Per-agent historical risk escalation tracking

### Autonomous Safety Suite (v4 — NEW)
| Feature | Description |
|---|---|
| 🔒 **Prompt Injection Detection** | 35+ adversarial patterns — DAN, jailbreaks, authority spoofing |
| 🧠 **Memory Integrity Checks** | Detects vocabulary drift, semantic reversals, velocity spikes |
| 🪪 **Agent IAM / RBAC** | 6 role types with verb-level enforcement & risk ceilings |
| 📈 **Predictive Risk Forecasting** | LIKELY_SAFE / AT_RISK / LIKELY_BLOCK heuristic predictions |
| 🔍 **Root Cause Analysis** | Identifies systemic governance failures + policy recommendations |
| 🔔 **Real-Time Alerting** | 7 trigger conditions, severity levels, webhook support |
| 💰 **Cost Monitoring** | INR/USD financial impact accounting per event |
| 🧪 **Sandbox Execution** | Simulates side-effects of WARN-range actions safely |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   React + Vite Frontend                      │
│  12 pages: Dashboard, Risk, Audit, Alerts, IAM, Cost, RCA… │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP (Vite proxy → localhost:8000)
┌──────────────────────▼──────────────────────────────────────┐
│                FastAPI Backend (30+ endpoints)               │
│                                                             │
│  v4 Governance Pipeline:                                    │
│  IAM ► Injection ► Memory ► Risk Engine ► NL Policy        │
│  ► Compliance ► Drift ► Trust ► Predict ► Sandbox          │
│  ► Cost ► Alert ► Audit ► Response                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
          ┌────────────┴──────────────┐
          │                           │
┌─────────▼──────────┐   ┌───────────▼─────────┐
│  LangChain +        │   │  SQLite Audit Store  │
│  LangGraph Agent   │   │  (6 v4 columns)      │
│  (local fallback)  │   └─────────────────────-┘
└────────────────────┘
```

---

## 🚀 Quick Start

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS/Linux

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API Docs: **http://localhost:8000/docs**

### Frontend
```bash
cd Frontend
npm install
npm run dev
```

App: **http://localhost:5173**

### Environment Variables (optional)
```env
# backend/.env
OPENAI_API_KEY=your-key-here   # Leave unset for local fallback mode
```

---

## 🧪 Testing

```bash
cd backend
python test_integration.py
```

```
✅  143 / 143 tests passing
    Sections: System, Agent Pipeline, Internal APIs, Audit, Reports,
              Trust, Drift, NL Policies, Timeline, Chains, Simulation,
              Frontend Connectivity, v4 Safety Features (NEW)
```

---

## 📡 Key API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/agent/run` | Full v4 governance evaluation |
| `GET` | `/api/v1/alerts` | Real-time alert feed |
| `POST` | `/api/v1/alerts/test` | Trigger test alert |
| `GET` | `/api/v1/analytics/rca` | Root Cause Analysis |
| `GET` | `/api/v1/predict` | Risk forecasts for all agents |
| `GET` | `/api/v1/cost` | Financial impact dashboard |
| `GET` | `/api/v1/iam/roles` | IAM role registry |
| `POST` | `/api/v1/iam/assign` | Assign role to agent |
| `POST` | `/api/v1/iam/check` | Permission check |
| `POST` | `/api/v1/policies/nl` | Create NL governance policy |
| `GET` | `/api/v1/audit/history` | Full audit trail |
| `GET` | `/api/v1/report/summary` | CEO business report |

Full interactive docs: **http://localhost:8000/docs**

---

## 📁 Project Structure

```
AI Agent/
├── backend/
│   ├── app/
│   │   ├── api/routes/         # FastAPI routers
│   │   │   ├── agent.py        # Core agent pipeline
│   │   │   ├── alerts.py       # v4: Real-time alerts
│   │   │   ├── analytics.py    # v4: RCA + predictions + cost
│   │   │   ├── iam.py          # v4: Agent IAM
│   │   │   ├── policies.py     # NL Policy-as-Code
│   │   │   ├── audit.py        # Audit trail
│   │   │   ├── report.py       # Business reports
│   │   │   ├── timeline.py     # Risk timeline
│   │   │   └── chain.py        # Multi-agent chains
│   │   ├── services/
│   │   │   ├── agent_service.py        # 8-stage pipeline
│   │   │   ├── injection_detector.py   # v4: Injection detection
│   │   │   ├── memory_integrity.py     # v4: Memory checks
│   │   │   ├── iam_service.py          # v4: RBAC
│   │   │   ├── prediction_engine.py    # v4: Forecasting
│   │   │   ├── rca_engine.py           # v4: Root cause
│   │   │   ├── alert_service.py        # v4: Alerting
│   │   │   ├── cost_engine.py          # v4: Cost tracking
│   │   │   ├── sandbox_service.py      # v4: Sandbox
│   │   │   ├── risk_engine.py          # Hybrid risk scoring
│   │   │   ├── trust_service.py        # Trust scores
│   │   │   ├── drift_service.py        # Drift detection
│   │   │   └── policy_parser.py        # NL policy engine
│   │   ├── agents/             # LangChain + LangGraph
│   │   ├── core/config.py      # All configuration
│   │   └── main.py             # FastAPI app entry
│   ├── database/audit_store.py # SQLite + v4 schema
│   ├── test_integration.py     # 143 integration tests
│   └── requirements.txt
│
└── Frontend/
    ├── src/app/
    │   ├── components/
    │   │   ├── DashboardPage.tsx
    │   │   ├── AlertsPage.tsx       # v4: NEW
    │   │   ├── RcaPage.tsx          # v4: NEW
    │   │   ├── PredictPage.tsx      # v4: NEW
    │   │   ├── IamPage.tsx          # v4: NEW
    │   │   ├── CostPage.tsx         # v4: NEW
    │   │   ├── Sidebar.tsx          # v4 Safety Suite nav
    │   │   └── ...
    │   └── routes.tsx
    └── package.json
```

---

## 🔐 Security Model

```
Every agent request passes through:

1. IAM Gate         → RBAC role check, verb block, risk ceiling
2. Injection Screen → 35+ adversarial pattern detection
3. Memory Integrity → Vocabulary baseline drift analysis
4. Risk Engine      → Hybrid 5-factor + penalty scoring
5. Kill Switch      → Hard BLOCK if risk > 70
6. NL Policy Eval   → Natural language → constraint enforcement
7. Compliance Map   → GDPR / SOC2 / ISO27001 / HIPAA / PCI-DSS
8. Audit + Alert    → SQLite persistence + real-time alerts
```

---

## 💰 Financial Model

| Decision | Impact |
|---|---|
| **BLOCK** | ₹ 69,444 saved per event (data breach prevention) |
| **WARN** | ₹ 6,944 monitoring overhead |
| **ALLOW** | ₹ 694 baseline operational cost |

---

## 📜 License

MIT License — Built for Sunhacks 2026

---

*AI Governance & Observability Platform v4.0 — Autonomous AI Safety*
