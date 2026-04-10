import React, { useEffect, useState } from 'react';
import { DollarSign, RefreshCw, TrendingUp, Shield, AlertTriangle } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface AgentCost {
  agent_id: string;
  block_events: number;
  warn_events: number;
  allow_events: number;
  cost_saved: number;
  cost_incurred: number;
  net_savings: number;
  cost_saved_fmt?: string;
  cost_incurred_fmt?: string;
  last_updated?: string;
}

interface CostSummary {
  total_events: number;
  total_cost_saved: number;
  total_cost_incurred: number;
  net_impact: number;
  roi_percentage: number;
  total_cost_saved_fmt: string;
  total_cost_incurred_fmt: string;
  net_impact_fmt: string;
  total_cost_saved_usd: string;
  net_impact_usd: string;
  per_event_rates: { block_saves: string; warn_overhead: string; allow_baseline: string };
  top_agents_by_savings: AgentCost[];
  currency: string;
}

export default function CostPage() {
  const [summary, setSummary] = useState<CostSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [currency, setCurrency] = useState<'INR' | 'USD'>('INR');

  const fetchCost = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/cost');
      const json = await res.json();
      setSummary(json?.data ?? json);
    } catch (e) { console.error(e); } finally { setLoading(false); }
  };

  useEffect(() => { fetchCost(); }, []);

  if (loading) return <div style={{ padding: 32, color: '#64748b', fontFamily: 'Inter, sans-serif' }}>Loading cost analytics...</div>;

  const s = summary;
  const fmtNum = (n: number) => currency === 'INR'
    ? `₹ ${n.toLocaleString('en-IN')}`
    : `$ ${(n / 83.5).toLocaleString('en-US', { maximumFractionDigits: 0 })}`;

  const chartData = s?.top_agents_by_savings.slice(0, 8).map(a => ({
    name: a.agent_id.substring(0, 12),
    saved: Math.round(a.cost_saved),
    cost: Math.round(a.cost_incurred),
  })) || [];

  return (
    <div style={{ padding: '32px', fontFamily: 'Inter, sans-serif', minHeight: '100vh' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 28 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: 'linear-gradient(135deg,#f9ca24,#f0932b)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <DollarSign size={20} color="#fff" />
            </div>
            <h1 style={{ margin: 0, fontSize: 26, fontWeight: 700, color: '#e2e8f0' }}>Cost & Financial Impact</h1>
          </div>
          <p style={{ margin: 0, color: '#64748b', fontSize: 14 }}>Real-time governance cost tracking — savings, overhead, and ROI</p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <div style={{ display: 'flex', background: 'rgba(15,23,42,0.7)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 8, overflow: 'hidden' }}>
            {(['INR', 'USD'] as const).map(c => (
              <button key={c} onClick={() => setCurrency(c)} style={{ padding: '7px 16px', border: 'none', background: currency === c ? 'rgba(249,202,36,0.2)' : 'transparent', color: currency === c ? '#f9ca24' : '#64748b', fontSize: 13, cursor: 'pointer', fontWeight: 600 }}>{c}</button>
            ))}
          </div>
          <button onClick={fetchCost} style={{ padding: '8px 14px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(30,41,59,0.6)', color: '#94a3b8', cursor: 'pointer' }}>
            <RefreshCw size={14} />
          </button>
        </div>
      </div>

      {!s ? <div style={{ color: '#64748b' }}>No cost data yet. Run some evaluations.</div> : (
        <>
          {/* KPI cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 24 }}>
            <div style={{ background: 'rgba(46,213,115,0.08)', border: '1px solid rgba(46,213,115,0.3)', borderRadius: 14, padding: '20px 22px' }}>
              <Shield size={20} color="#2ed573" style={{ marginBottom: 8 }} />
              <div style={{ fontSize: 22, fontWeight: 700, color: '#2ed573' }}>{fmtNum(s.total_cost_saved)}</div>
              <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>Total Cost Saved</div>
              <div style={{ fontSize: 11, color: '#2ed573', marginTop: 4, opacity: 0.7 }}>
                {currency === 'INR' ? s.total_cost_saved_usd : s.total_cost_saved_fmt}
              </div>
            </div>
            <div style={{ background: 'rgba(255,71,87,0.08)', border: '1px solid rgba(255,71,87,0.3)', borderRadius: 14, padding: '20px 22px' }}>
              <AlertTriangle size={20} color="#ff4757" style={{ marginBottom: 8 }} />
              <div style={{ fontSize: 22, fontWeight: 700, color: '#ff4757' }}>{fmtNum(s.total_cost_incurred)}</div>
              <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>Monitoring Overhead</div>
            </div>
            <div style={{ background: 'rgba(249,202,36,0.08)', border: '1px solid rgba(249,202,36,0.3)', borderRadius: 14, padding: '20px 22px' }}>
              <TrendingUp size={20} color="#f9ca24" style={{ marginBottom: 8 }} />
              <div style={{ fontSize: 22, fontWeight: 700, color: '#f9ca24' }}>{fmtNum(s.net_impact)}</div>
              <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>Net Governance Impact</div>
              <div style={{ fontSize: 11, color: '#f9ca24', marginTop: 4, opacity: 0.7 }}>
                {currency === 'INR' ? s.net_impact_usd : s.net_impact_fmt}
              </div>
            </div>
            <div style={{ background: 'rgba(116,185,255,0.08)', border: '1px solid rgba(116,185,255,0.3)', borderRadius: 14, padding: '20px 22px' }}>
              <DollarSign size={20} color="#74b9ff" style={{ marginBottom: 8 }} />
              <div style={{ fontSize: 22, fontWeight: 700, color: '#74b9ff' }}>{s.roi_percentage}%</div>
              <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>Governance ROI</div>
              <div style={{ fontSize: 11, color: '#74b9ff', marginTop: 4, opacity: 0.7 }}>{s.total_events} events tracked</div>
            </div>
          </div>

          {/* Chart */}
          {chartData.length > 0 && (
            <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px', marginBottom: 20 }}>
              <h3 style={{ margin: '0 0 16px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>💰 Cost Saved vs. Overhead by Agent</h3>
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="savedGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2ed573" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#2ed573" stopOpacity={0.03} />
                    </linearGradient>
                    <linearGradient id="costGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ff4757" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#ff4757" stopOpacity={0.03} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(51,65,85,0.3)" />
                  <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 11 }} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: 'rgba(15,23,42,0.95)', border: '1px solid rgba(51,65,85,0.5)', borderRadius: 8 }} labelStyle={{ color: '#e2e8f0' }} />
                  <Area type="monotone" dataKey="saved" stroke="#2ed573" fill="url(#savedGrad)" name="Cost Saved (₹)" />
                  <Area type="monotone" dataKey="cost" stroke="#ff4757" fill="url(#costGrad)" name="Overhead (₹)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Per-agent table */}
          <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px', marginBottom: 20 }}>
            <h3 style={{ margin: '0 0 16px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>📊 Per-Agent Breakdown</h3>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(51,65,85,0.5)' }}>
                  {['Agent', 'Blocks', 'Warns', 'Allows', 'Cost Saved', 'Overhead', 'Net Impact'].map(h => (
                    <th key={h} style={{ padding: '8px 12px', textAlign: 'left', fontSize: 11, color: '#64748b', fontWeight: 600 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {s.top_agents_by_savings.map((a, i) => (
                  <tr key={i} style={{ borderBottom: '1px solid rgba(30,41,59,0.4)' }}>
                    <td style={{ padding: '10px 12px', fontSize: 13, color: '#94a3b8' }}>{a.agent_id}</td>
                    <td style={{ padding: '10px 12px', fontSize: 13, color: '#ff4757' }}>{a.block_events}</td>
                    <td style={{ padding: '10px 12px', fontSize: 13, color: '#ffa502' }}>{a.warn_events}</td>
                    <td style={{ padding: '10px 12px', fontSize: 13, color: '#2ed573' }}>{a.allow_events}</td>
                    <td style={{ padding: '10px 12px', fontSize: 13, color: '#2ed573', fontWeight: 600 }}>{fmtNum(a.cost_saved)}</td>
                    <td style={{ padding: '10px 12px', fontSize: 13, color: '#ff4757' }}>{fmtNum(a.cost_incurred)}</td>
                    <td style={{ padding: '10px 12px', fontSize: 13, color: a.net_savings >= 0 ? '#2ed573' : '#ff4757', fontWeight: 600 }}>{fmtNum(a.net_savings)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {s.top_agents_by_savings.length === 0 && <div style={{ textAlign: 'center', color: '#64748b', padding: '20px 0' }}>No cost data yet — run some agent evaluations</div>}
          </div>

          {/* Rate card */}
          <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '16px 22px' }}>
            <h3 style={{ margin: '0 0 12px', color: '#e2e8f0', fontSize: 14, fontWeight: 600 }}>⚖️ Per-Event Rate Card</h3>
            <div style={{ display: 'flex', gap: 20 }}>
              <div><span style={{ color: '#2ed573', fontSize: 13 }}>BLOCK saves:</span> <span style={{ color: '#94a3b8', fontSize: 13, fontWeight: 600 }}>{s.per_event_rates.block_saves} / event</span></div>
              <div><span style={{ color: '#ffa502', fontSize: 13 }}>WARN overhead:</span> <span style={{ color: '#94a3b8', fontSize: 13, fontWeight: 600 }}>{s.per_event_rates.warn_overhead} / event</span></div>
              <div><span style={{ color: '#64748b', fontSize: 13 }}>ALLOW baseline:</span> <span style={{ color: '#94a3b8', fontSize: 13, fontWeight: 600 }}>{s.per_event_rates.allow_baseline} / event</span></div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
