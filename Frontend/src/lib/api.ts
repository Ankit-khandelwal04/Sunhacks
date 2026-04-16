/**
 * API Client — typed, error-handled wrapper for all backend endpoints.
 * Base URL is empty in dev (uses Vite proxy), configurable for production.
 */

const BASE = import.meta.env.VITE_API_BASE ?? '';

// ─── Generic fetcher ──────────────────────────────────────────────────────

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) throw new Error(`API ${path} failed: ${res.status}`);
  const json = await res.json();
  // Unwrap standard envelope { status, data } if present
  return (json?.data ?? json) as T;
}

const get  = <T>(path: string) => request<T>(path);
const post = <T>(path: string, body: unknown) =>
  request<T>(path, { method: 'POST', body: JSON.stringify(body) });
const del  = <T>(path: string) => request<T>(path, { method: 'DELETE' });

// ─── Types ────────────────────────────────────────────────────────────────

export interface AuditStats {
  total: number;
  allowed: number;
  warned: number;
  blocked: number;
  high_risk: number;
  avg_risk: number;
  top_agents: { agent_id: string; cnt: number; avg_risk: number; blocks: number }[];
}

export interface AuditEntry {
  id: number;
  timestamp: string;
  agent_id: string;
  action: string;
  risk_score: number;
  decision: 'ALLOW' | 'WARN' | 'BLOCK';
  confidence: number;
  kill_switch: boolean;
  policy_violations: unknown[];
  reasoning: string[];
  compliance_flags: (string | Record<string, string>)[];
  drift_detected: boolean;
  drift_score: number;
  chain_id: string | null;
}

export interface AgentRunResult {
  request_id: string;
  agent_id: string;
  decision: 'ALLOW' | 'WARN' | 'BLOCK';
  risk_score: number;
  confidence: number;
  reasoning: string[];
  kill_switch_activated: boolean;
  reason: string;
  mode: string;
  processing_time_ms: number;
  compliance_flags: (string | Record<string, string>)[];
  drift_detected: boolean;
  drift_score: number;
  score_breakdown: Record<string, number>;
  nl_policy_violations: unknown[];
}

export interface TrustScore {
  agent_id: string;
  trust_score: number;
  level: 'TRUSTED' | 'CAUTION' | 'UNTRUSTED';
  total_actions: number;
  violations: number;
  warnings: number;
  safe_actions: number;
  consecutive_violations: number;
  drift_detected: boolean;
  drift_score: number;
  last_updated: string;
}

export interface BusinessReport {
  report_date: string;
  period: string;
  total_requests: number;
  allowed_actions: number;
  warned_actions: number;
  blocked_actions: number;
  high_risk_percentage: number;
  risk_exposure: string;
  estimated_loss_prevented: string;
  top_risks: string[];
  top_agents_by_risk: { agent_id: string; blocks: number; avg_risk: number }[];
  recommendation: string;
  trust_summary: { agent_id: string; trust_score: number; level: string }[];
}

export interface NLPolicy {
  id: string;
  name: string;
  raw_policy: string;
  constraint: string;
  condition: string;
  time_window: string;
  sensitivity: string;
  target: string;
  severity: string;
  description: string;
  active: boolean;
  created_at: string;
}

export interface SimulationResult {
  scenario_name: string;
  agent_id: string;
  total_steps: number;
  blocked_steps: number;
  final_outcome: string;
  steps: {
    step: number;
    action: string;
    decision: string;
    risk_score: number;
    confidence: number;
    kill_switch: boolean;
    reasoning: string[];
    compliance_flags: (string | Record<string, string>)[];
  }[];
}

export interface TimelineEntry {
  time: string;
  risk: number;
  decision: string;
  confidence: number;
  kill_switch: boolean;
  drift_detected: boolean;
  drift_score: number;
}

export interface AgentTimeline {
  agent_id: string;
  total_events: number;
  avg_risk: number;
  peak_risk: number;
  risk_trend: string;
  block_events: number;
  drift_events: number;
  timeline: TimelineEntry[];
}

export interface RiskEvaluateResult {
  risk_score: number;
  level: string;
  reason: string;
  score_breakdown: Record<string, number>;
  detected_keywords: string[];
  policy_violations: unknown[];
}

export interface SystemStatus {
  status: 'healthy' | 'degraded' | 'down';
  services: {
    api: boolean;
    risk_engine: boolean;
    agent_pipeline: boolean;
    database: boolean;
    ollama: boolean;
  };
  metrics: {
    total_evaluations: number;
    blocks_prevented: number;
    money_saved_inr: number;
  };
  timestamp: string;
  uptime_info: {
    all_services_count: number;
    healthy_services_count: number;
    critical_services_healthy: boolean;
  };
}

// ─── Audit ─────────────────────────────────────────────────────────────────

export const auditApi = {
  stats: () => get<AuditStats>('/api/v1/audit/stats'),

  history: (params?: {
    agent_id?: string;
    decision?: string;
    min_risk?: number;
    limit?: number;
  }) => {
    const q = new URLSearchParams();
    if (params?.agent_id)  q.set('agent_id', params.agent_id);
    if (params?.decision)  q.set('decision', params.decision);
    if (params?.min_risk != null) q.set('min_risk', String(params.min_risk));
    if (params?.limit)     q.set('limit', String(params.limit));
    const qs = q.toString();
    return get<{ total: number; entries: AuditEntry[] }>(
      `/api/v1/audit/history${qs ? `?${qs}` : ''}`
    );
  },
};

// ─── Agent ─────────────────────────────────────────────────────────────────

export const agentApi = {
  run: (input: string, agentId = 'dashboard_agent', extra: Partial<{
    parent_agent_id: string;
    chain_id: string;
    chain_depth: number;
    context: string;
  }> = {}) =>
    post<AgentRunResult>('/agent/run', {
      input, agent_id: agentId, ...extra,
    }),

  trust: (agentId: string) =>
    get<TrustScore & { drift: { drift_detected: boolean; drift_score: number } }>(
      `/agent/trust/${agentId}`
    ),

  allTrust: () =>
    get<{ agents: TrustScore[]; total: number }>('/agent/trust'),

  drift: (agentId: string) =>
    get<{ agent_id: string; drift: { drift_detected: boolean; drift_score: number; details: Record<string, unknown> }; baseline: unknown; interpretation: string }>(
      `/agent/drift/${agentId}`
    ),

  timeline: (agentId: string, limit = 100) =>
    get<AgentTimeline>(`/api/v1/agents/${agentId}/timeline?limit=${limit}`),

  simulateCustom: (body: { scenario_name?: string; steps: string[]; agent_id?: string }) =>
    post<SimulationResult>('/agent/simulate/custom', body),

  simulateAll: () =>
    post<{ total_scenarios: number; threats_neutralized: number; scenarios: unknown[] }>(
      '/agent/simulate', {}
    ),
};

// ─── Report ────────────────────────────────────────────────────────────────

export const reportApi = {
  summary: () => get<BusinessReport>('/api/v1/report/summary'),
};

// ─── Risk ──────────────────────────────────────────────────────────────────

export const riskApi = {
  evaluate: (action: string, agentId = 'risk_page') =>
    post<RiskEvaluateResult>('/api/v1/risk/evaluate', {
      action, agent_id: agentId,
    }),
};

// ─── Policies ─────────────────────────────────────────────────────────────

export const policyApi = {
  list: () =>
    get<{ total: number; policies: NLPolicy[] }>('/api/v1/policies/nl'),

  create: (name: string, policy: string) =>
    post<NLPolicy>('/api/v1/policies/nl', { name, policy }),

  deactivate: (id: string) =>
    del<{ deactivated: boolean }>(`/api/v1/policies/nl/${id}`),

  evaluate: (action: string) =>
    post<{
      action: string;
      violations: { policy_name: string; constraint: string; reason: string }[];
      nl_constraint: string;
      summary: string;
    }>('/api/v1/policies/nl/evaluate', { action }),
};

// ─── System ───────────────────────────────────────────────────────────────

export const systemApi = {
  status: () => get<SystemStatus>('/api/v1/system/status'),
};
