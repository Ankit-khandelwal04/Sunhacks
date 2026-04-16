import React, { useEffect, useState } from 'react';
import { Search, RefreshCw, TrendingUp, Users, FileText, Lightbulb } from 'lucide-react';

interface Pattern { category: string; occurrences: number; percentage: number; keywords: string[] }
interface Violation { rule: string; count: number; percentage: number }
interface AffectedAgent { agent_id: string; blocks: number; avg_risk: number }
interface Stats { total: number; blocked: number; warned: number; allowed: number; block_rate: number; avg_risk: number }

interface RCAData {
  analysis_scope: string;
  root_cause: string;
  top_patterns: Pattern[];
  top_violations: Violation[];
  affected_agents: AffectedAgent[];
  recommended_policy: string;
  insights: string[];
  stats: Stats;
}

const categoryColors: Record<string, string> = {
  data_deletion:      '#ff4757',
  data_exfiltration:  '#ff6b81',
  access_control:     '#ffa502',
  bulk_operations:    '#eccc68',
  audit_tampering:    '#ff4757',
  api_abuse:          '#a29bfe',
  injection_attacks:  '#fd79a8',
  credential_operations: '#74b9ff',
};

export default function RcaPage() {
  const [data, setData] = useState<RCAData | null>(null);
  const [loading, setLoading] = useState(true);
  const [agentFilter, setAgentFilter] = useState('');

  const fetchRca = async () => {
    setLoading(true);
    try {
      const url = agentFilter ? `/api/v1/analytics/rca/${encodeURIComponent(agentFilter)}` : '/api/v1/analytics/rca?limit=200';
      const res = await fetch(url);
      const json = await res.json();
      setData(json?.data ?? json);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchRca(); }, []);

  const StatCard = ({ label, value, color }: { label: string; value: string | number; color: string }) => (
    <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 12, padding: '16px 20px' }}>
      <div style={{ fontSize: 24, fontWeight: 700, color }}>{value}</div>
      <div style={{ fontSize: 12, color: '#ffffff', marginTop: 2 }}>{label}</div>
    </div>
  );

  return (
    <div style={{ padding: '32px', fontFamily: 'Inter, sans-serif', minHeight: '100vh' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 28 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: 'linear-gradient(135deg,#a78bfa,#7c3aed)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Search size={20} color="#fff" />
            </div>
            <h1 style={{ margin: 0, fontSize: 26, fontWeight: 700, color: '#0F172A' }}>Root Cause Analysis</h1>
          </div>
          <p style={{ margin: 0, color: '#64748b', fontSize: 14 }}>
            Identifies systemic governance failures, risk patterns, and policy recommendations
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <input value={agentFilter} onChange={e => setAgentFilter(e.target.value)} placeholder="Filter by agent_id..." style={{ padding: '8px 14px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(15,23,42,0.7)', color: '#e2e8f0', fontSize: 13, width: 180 }} />
          <button onClick={fetchRca} style={{ padding: '8px 18px', borderRadius: 8, border: 'none', background: 'linear-gradient(135deg,#a78bfa,#7c3aed)', color: '#fff', fontSize: 13, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}>
            <RefreshCw size={14} /> Analyze
          </button>
        </div>
      </div>

      {loading ? <div style={{ textAlign: 'center', color: '#64748b', paddingTop: 60 }}>Analyzing audit logs...</div> : !data ? null : (
        <>
          {/* Stats row */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 12, marginBottom: 24 }}>
            <StatCard label="Total Events" value={data.stats.total} color="#a78bfa" />
            <StatCard label="Blocked" value={data.stats.blocked} color="#ff4757" />
            <StatCard label="Warned" value={data.stats.warned} color="#ffa502" />
            <StatCard label="Allowed" value={data.stats.allowed} color="#2ed573" />
            <StatCard label="Block Rate %" value={`${data.stats.block_rate}%`} color={data.stats.block_rate > 30 ? '#ff4757' : data.stats.block_rate > 10 ? '#ffa502' : '#2ed573'} />
            <StatCard label="Avg Risk" value={data.stats.avg_risk} color="#74b9ff" />
          </div>

          {/* Root Cause Banner */}
          <div style={{ background: 'rgba(15,23,42,0.7)', border: '1px solid rgba(167,139,250,0.3)', borderRadius: 14, padding: '20px 24px', marginBottom: 24 }}>
            <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
              <div style={{ width: 32, height: 32, borderRadius: 8, background: 'rgba(167,139,250,0.2)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <TrendingUp size={16} color="#a78bfa" />
              </div>
              <div>
                <div style={{ fontSize: 13, fontWeight: 600, color: '#a78bfa', marginBottom: 4 }}>ROOT CAUSE FINDING</div>
                <div style={{ fontSize: 14, color: '#cbd5e1', lineHeight: 1.5 }}>{data.root_cause}</div>
              </div>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>
            {/* Top Patterns */}
            <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
              <h3 style={{ margin: '0 0 16px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>🎯 Top Risk Patterns</h3>
              {data.top_patterns.length === 0 ? <div style={{ color: '#64748b', fontSize: 13 }}>No patterns detected</div> : data.top_patterns.map((p, i) => (
                <div key={i} style={{ marginBottom: 14 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <span style={{ fontSize: 13, color: '#e2e8f0', fontWeight: 500 }}>{p.category.replace(/_/g, ' ')}</span>
                    <span style={{ fontSize: 12, color: categoryColors[p.category] || '#94a3b8' }}>{p.occurrences} hits ({p.percentage}%)</span>
                  </div>
                  <div style={{ background: 'rgba(30,41,59,0.6)', height: 6, borderRadius: 3 }}>
                    <div style={{ width: `${Math.min(p.percentage, 100)}%`, height: '100%', borderRadius: 3, background: categoryColors[p.category] || '#a78bfa' }} />
                  </div>
                  <div style={{ fontSize: 11, color: '#475569', marginTop: 4 }}>{p.keywords.slice(0, 3).join(', ')}</div>
                </div>
              ))}
            </div>

            {/* Policy Violations + Agents */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
                <h3 style={{ margin: '0 0 14px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>
                  <FileText size={15} style={{ marginRight: 6, verticalAlign: 'middle' }} />Policy Violations
                </h3>
                {data.top_violations.length === 0 ? <div style={{ color: '#64748b', fontSize: 13 }}>No violations</div> : data.top_violations.map((v, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid rgba(30,41,59,0.5)' }}>
                    <span style={{ fontSize: 13, color: '#94a3b8' }}>{v.rule}</span>
                    <span style={{ fontSize: 12, color: '#ff4757', fontWeight: 600 }}>{v.count}×</span>
                  </div>
                ))}
              </div>

              <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
                <h3 style={{ margin: '0 0 14px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>
                  <Users size={15} style={{ marginRight: 6, verticalAlign: 'middle' }} />Affected Agents
                </h3>
                {data.affected_agents.length === 0 ? <div style={{ color: '#64748b', fontSize: 13 }}>No agents flagged</div> : data.affected_agents.map((a, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid rgba(30,41,59,0.5)' }}>
                    <span style={{ fontSize: 13, color: '#94a3b8' }}>{a.agent_id}</span>
                    <div style={{ display: 'flex', gap: 12 }}>
                      <span style={{ fontSize: 12, color: '#ff4757' }}>{a.blocks} blocks</span>
                      <span style={{ fontSize: 12, color: '#ffa502' }}>Risk {a.avg_risk}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Policy Recommendation */}
          <div style={{ background: 'rgba(46,213,115,0.07)', border: '1px solid rgba(46,213,115,0.25)', borderRadius: 14, padding: '18px 22px', marginBottom: 20 }}>
            <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
              <Lightbulb size={20} color="#2ed573" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <div style={{ fontSize: 13, fontWeight: 600, color: '#2ed573', marginBottom: 4 }}>RECOMMENDED POLICY</div>
                <div style={{ fontSize: 13, color: '#94a3b8' }}>{data.recommended_policy}</div>
              </div>
            </div>
          </div>

          {/* Insights */}
          <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
            <h3 style={{ margin: '0 0 14px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>💡 AI Insights</h3>
            {data.insights.map((ins, i) => (
              <div key={i} style={{ display: 'flex', gap: 10, padding: '8px 0', borderBottom: i < data.insights.length - 1 ? '1px solid rgba(30,41,59,0.5)' : 'none' }}>
                <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#a78bfa', flexShrink: 0, marginTop: 7 }} />
                <span style={{ fontSize: 13, color: '#94a3b8' }}>{ins}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
