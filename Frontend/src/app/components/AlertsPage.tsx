import React, { useEffect, useState, useRef } from 'react';
import { Bell, AlertTriangle, AlertOctagon, Info, RefreshCw, Trash2, Wifi } from 'lucide-react';

interface Alert {
  id: string;
  timestamp: string;
  severity: 'INFO' | 'WARNING' | 'CRITICAL';
  type: string;
  agent_id: string;
  title: string;
  message: string;
  data: Record<string, unknown>;
  read: boolean;
}

const severityConfig = {
  CRITICAL: { icon: AlertOctagon, color: '#ff4757', bg: 'rgba(255,71,87,0.12)', border: 'rgba(255,71,87,0.4)', label: 'Critical' },
  WARNING:  { icon: AlertTriangle, color: '#ffa502', bg: 'rgba(255,165,2,0.12)', border: 'rgba(255,165,2,0.4)', label: 'Warning' },
  INFO:     { icon: Info, color: '#70a1ff', bg: 'rgba(112,161,255,0.12)', border: 'rgba(112,161,255,0.35)', label: 'Info' },
};

const typeLabels: Record<string, string> = {
  consecutive_blocks:          'Consecutive Blocks',
  consecutive_blocks_critical: 'Critical Block Streak',
  drift_spike:                 'Drift Spike',
  injection_attempt:           'Prompt Injection',
  trust_critical:              'Low Trust',
  iam_violation:               'IAM Violation',
  extreme_risk:                'Extreme Risk',
};

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [counts, setCounts] = useState({ CRITICAL: 0, WARNING: 0, INFO: 0 });
  const [total, setTotal] = useState(0);
  const [filter, setFilter] = useState<string>('ALL');
  const [loading, setLoading] = useState(true);
  const [live, setLive] = useState(true);
  const intervalRef = useRef<number | null>(null);

  const fetchAlerts = async () => {
    try {
      const sev = filter !== 'ALL' ? `?severity=${filter}` : '';
      const res = await fetch(`/api/v1/alerts${sev}&limit=100`);
      const json = await res.json();
      const data = json?.data ?? json;
      setAlerts(data.alerts || []);
      setCounts(data.counts || { CRITICAL: 0, WARNING: 0, INFO: 0 });
      setTotal(data.total || 0);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
    if (live) {
      intervalRef.current = window.setInterval(fetchAlerts, 5000);
    }
    return () => { if (intervalRef.current) clearInterval(intervalRef.current); };
  }, [filter, live]);

  const handleClear = async () => {
    await fetch('/api/v1/alerts/clear', { method: 'DELETE' });
    fetchAlerts();
  };

  const handleTest = async () => {
    await fetch('/api/v1/alerts/test', { method: 'POST' });
    setTimeout(fetchAlerts, 500);
  };

  const handleMarkRead = async (id: string) => {
    await fetch(`/api/v1/alerts/${id}/read`, { method: 'PATCH' });
    setAlerts(prev => prev.map(a => a.id === id ? { ...a, read: true } : a));
  };

  const timeAgo = (ts: string) => {
    const diff = Date.now() - new Date(ts).getTime();
    const s = Math.floor(diff / 1000);
    if (s < 60) return `${s}s ago`;
    if (s < 3600) return `${Math.floor(s / 60)}m ago`;
    return `${Math.floor(s / 3600)}h ago`;
  };

  const displayed = alerts.filter(a => filter === 'ALL' || a.severity === filter);

  return (
    <div style={{ padding: '32px', fontFamily: 'Inter, sans-serif', background: 'transparent', minHeight: '100vh' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '28px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: 'linear-gradient(135deg,#ff4757,#c0392b)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Bell size={20} color="#fff" />
            </div>
            <h1 style={{ margin: 0, fontSize: 26, fontWeight: 700, color: '#0F172A' }}>Real-Time Alert Center</h1>
            {/* Live indicator */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, background: live ? 'rgba(46,213,115,0.15)' : 'rgba(100,100,100,0.15)', padding: '4px 12px', borderRadius: 20, border: `1px solid ${live ? 'rgba(46,213,115,0.4)' : 'rgba(100,100,100,0.3)'}` }}>
              <Wifi size={12} color={live ? '#2ed573' : '#888'} />
              <span style={{ fontSize: 12, color: live ? '#2ed573' : '#888', fontWeight: 600 }}>{live ? 'LIVE' : 'PAUSED'}</span>
            </div>
          </div>
          <p style={{ margin: 0, color: '#64748b', fontSize: 14 }}>
            {total} total alerts — auto-refreshes every 5 seconds
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button onClick={() => setLive(!live)} style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(30,41,59,0.6)', color: '#94a3b8', cursor: 'pointer', fontSize: 13 }}>
            {live ? 'Pause' : 'Resume'} Live
          </button>
          <button onClick={handleTest} style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid rgba(255,165,2,0.4)', background: 'rgba(255,165,2,0.1)', color: '#ffa502', cursor: 'pointer', fontSize: 13 }}>
            Send Test Alert
          </button>
          <button onClick={handleClear} style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid rgba(255,71,87,0.3)', background: 'rgba(255,71,87,0.1)', color: '#ff4757', cursor: 'pointer', fontSize: 13, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Trash2 size={14} /> Clear All
          </button>
          <button onClick={fetchAlerts} style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(30,41,59,0.6)', color: '#94a3b8', cursor: 'pointer' }}>
            <RefreshCw size={14} />
          </button>
        </div>
      </div>

      {/* Severity summary cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 28 }}>
        {(['ALL', 'CRITICAL', 'WARNING', 'INFO'] as const).map(sev => {
          const cnt = sev === 'ALL' ? total : counts[sev] || 0;
          const cfg = sev !== 'ALL' ? severityConfig[sev] : null;
          const active = filter === sev;
          return (
            <button key={sev} onClick={() => setFilter(sev)} style={{ background: active ? (cfg?.bg || 'rgba(99,102,241,0.15)') : 'rgba(15,23,42,0.6)', border: `1.5px solid ${active ? (cfg?.border || 'rgba(99,102,241,0.4)') : 'rgba(30,41,59,0.8)'}`, borderRadius: 14, padding: '18px 20px', cursor: 'pointer', textAlign: 'left', transition: 'all 0.2s' }}>
              <div style={{ fontSize: 28, fontWeight: 700, color: cfg?.color || '#a78bfa', marginBottom: 4 }}>{cnt}</div>
              <div style={{ fontSize: 12, color: cfg?.color || '#94a3b8', fontWeight: 600 }}>{sev === 'ALL' ? 'ALL ALERTS' : sev}</div>
            </button>
          );
        })}
      </div>

      {/* Alert list */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        {loading ? (
          <div style={{ textAlign: 'center', color: '#64748b', paddingTop: 40 }}>Loading alerts...</div>
        ) : displayed.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '60px 0', color: '#64748b' }}>
            <Bell size={40} style={{ marginBottom: 16, opacity: 0.3 }} />
            <div style={{ fontSize: 16 }}>No alerts — system is operating normally</div>
            <div style={{ fontSize: 13, marginTop: 8 }}>Click <b>Send Test Alert</b> to generate a test event</div>
          </div>
        ) : displayed.map(alert => {
          const cfg = severityConfig[alert.severity] || severityConfig.INFO;
          const Icon = cfg.icon;
          return (
            <div key={alert.id} onClick={() => handleMarkRead(alert.id)} style={{ background: alert.read ? 'rgba(15,23,42,0.5)' : cfg.bg, border: `1px solid ${alert.read ? 'rgba(30,41,59,0.6)' : cfg.border}`, borderRadius: 14, padding: '18px 22px', cursor: 'pointer', display: 'flex', gap: 16, alignItems: 'flex-start', opacity: alert.read ? 0.7 : 1, transition: 'all 0.2s' }}>
              <div style={{ width: 36, height: 36, borderRadius: 10, background: `${cfg.color}22`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <Icon size={18} color={cfg.color} />
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 4 }}>
                  <span style={{ fontWeight: 600, color: alert.read ? '#94a3b8' : '#e2e8f0', fontSize: 14 }}>{alert.title}</span>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}>
                    <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 6, background: cfg.bg, color: cfg.color, border: `1px solid ${cfg.border}`, fontWeight: 600 }}>{alert.severity}</span>
                    <span style={{ fontSize: 11, color: '#64748b' }}>{timeAgo(alert.timestamp)}</span>
                    {!alert.read && <div style={{ width: 8, height: 8, borderRadius: '50%', background: cfg.color }} />}
                  </div>
                </div>
                <div style={{ fontSize: 13, color: '#94a3b8', marginBottom: 8 }}>{alert.message}</div>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 6, background: 'rgba(99,102,241,0.1)', color: '#818cf8', border: '1px solid rgba(99,102,241,0.2)' }}>
                    {typeLabels[alert.type] || alert.type}
                  </span>
                  <span style={{ fontSize: 11, color: '#475569' }}>Agent: {alert.agent_id}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
