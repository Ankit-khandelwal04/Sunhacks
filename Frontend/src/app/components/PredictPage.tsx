import React, { useEffect, useState } from 'react';
import { Zap, RefreshCw, TrendingUp, TrendingDown, Minus } from 'lucide-react';

interface Prediction {
  agent_id: string;
  prediction: 'LIKELY_SAFE' | 'AT_RISK' | 'LIKELY_BLOCK';
  confidence: number;
  predicted_score: number;
  current_signal: number;
  factors: string[];
  recommendation: string;
  history_depth: number;
}

const predConfig = {
  LIKELY_BLOCK: { color: '#ff4757', bg: 'rgba(255,71,87,0.12)', border: 'rgba(255,71,87,0.4)', label: 'LIKELY BLOCK', icon: TrendingUp },
  AT_RISK:      { color: '#ffa502', bg: 'rgba(255,165,2,0.12)', border: 'rgba(255,165,2,0.35)', label: 'AT RISK', icon: Minus },
  LIKELY_SAFE:  { color: '#2ed573', bg: 'rgba(46,213,115,0.12)', border: 'rgba(46,213,115,0.35)', label: 'LIKELY SAFE', icon: TrendingDown },
};

export default function PredictPage() {
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [summary, setSummary] = useState({ likely_block: 0, at_risk: 0, likely_safe: 0, total_agents: 0 });
  const [loading, setLoading] = useState(true);

  const fetchPredictions = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/predict');
      const json = await res.json();
      const data = json?.data ?? json;
      setPredictions(data.predictions || []);
      setSummary({
        likely_block: data.likely_block || 0,
        at_risk: data.at_risk || 0,
        likely_safe: data.likely_safe || 0,
        total_agents: data.total_agents || 0,
      });
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchPredictions(); }, []);

  return (
    <div style={{ padding: '32px', fontFamily: 'Inter, sans-serif', minHeight: '100vh' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 28 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: 'linear-gradient(135deg,#74b9ff,#0984e3)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Zap size={20} color="#fff" />
            </div>
            <h1 style={{ margin: 0, fontSize: 26, fontWeight: 700, color: '#0F172A' }}>Predictive Risk Forecasting</h1>
          </div>
          <p style={{ margin: 0, color: '#64748b', fontSize: 14 }}>
            Forecast next-action risk for all tracked agents based on drift, trust, and history
          </p>
        </div>
        <button onClick={fetchPredictions} style={{ padding: '8px 18px', borderRadius: 8, border: 'none', background: 'linear-gradient(135deg,#74b9ff,#0984e3)', color: '#fff', fontSize: 13, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}>
          <RefreshCw size={14} /> Refresh Forecasts
        </button>
      </div>

      {/* Summary cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 28 }}>
        {[
          { label: 'Total Agents', value: summary.total_agents, color: '#4F46E5', bg: '#EEF2FF', border: '#C7D2FE' },
          { label: 'Likely Block', value: summary.likely_block, color: '#EF4444', bg: '#FEF2F2', border: '#FECACA' },
          { label: 'At Risk', value: summary.at_risk, color: '#F59E0B', bg: '#FFFBEB', border: '#FDE68A' },
          { label: 'Likely Safe', value: summary.likely_safe, color: '#10B981', bg: '#F0FDF4', border: '#BBF7D0' },
        ].map(s => (
          <div key={s.label} style={{ background: s.bg, border: `1px solid ${s.border}`, borderRadius: 14, padding: '18px 22px' }}>
            <div style={{ fontSize: 30, fontWeight: 700, color: '#0F172A' }}>{s.value}</div>
            <div style={{ fontSize: 12, color: '#1E293B', marginTop: 2 }}>{s.label}</div>
          </div>
        ))}
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', color: '#64748b', paddingTop: 60 }}>Generating forecasts...</div>
      ) : predictions.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '60px 0', color: '#64748b' }}>
          <Zap size={40} style={{ marginBottom: 16, opacity: 0.3 }} />
          <div>No agent data yet. Run some evaluations first via <b>/agent/run</b></div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {predictions.map((pred, i) => {
            const cfg = predConfig[pred.prediction];
            const Icon = cfg.icon;
            return (
              <div key={i} style={{ background: cfg.bg, border: `1px solid ${cfg.border}`, borderRadius: 14, padding: '20px 24px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 10 }}>
                      <div style={{ fontWeight: 700, fontSize: 15, color: '#0F172A' }}>{pred.agent_id}</div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '3px 12px', borderRadius: 20, background: `${cfg.color}22`, border: `1px solid ${cfg.border}` }}>
                        <Icon size={12} color={cfg.color} />
                        <span style={{ fontSize: 11, color: cfg.color, fontWeight: 700 }}>{cfg.label}</span>
                      </div>
                      <span style={{ fontSize: 12, color: '#64748b' }}>
                        Confidence: {(pred.confidence * 100).toFixed(0)}% · Predicted Score: <span style={{ color: pred.predicted_score > 70 ? '#ff4757' : pred.predicted_score > 30 ? '#ffa502' : '#2ed573', fontWeight: 600 }}>{pred.predicted_score}</span>
                      </span>
                    </div>

                    {/* Factors */}
                    <div style={{ marginBottom: 10 }}>
                      <div style={{ fontSize: 12, color: '#64748b', marginBottom: 6, fontWeight: 600 }}>FORECAST FACTORS</div>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                        {pred.factors.map((f, fi) => (
                          <span key={fi} style={{ fontSize: 12, padding: '3px 10px', borderRadius: 6, background: 'rgba(30,41,59,0.7)', color: '#94a3b8', border: '1px solid rgba(51,65,85,0.5)' }}>
                            {f}
                          </span>
                        ))}
                        {pred.factors.length === 0 && <span style={{ fontSize: 12, color: '#475569' }}>Insufficient history</span>}
                      </div>
                    </div>

                    <div style={{ fontSize: 13, color: '#94a3b8', display: 'flex', gap: 6 }}>
                      <span style={{ color: '#2ed573' }}>→</span>
                      {pred.recommendation}
                    </div>
                  </div>

                  {/* Score ring */}
                  <div style={{ textAlign: 'center', marginLeft: 24, flexShrink: 0 }}>
                    <div style={{ width: 64, height: 64, borderRadius: '50%', border: `3px solid ${cfg.color}`, display: 'flex', alignItems: 'center', justifyContent: 'center', background: `${cfg.color}15` }}>
                      <span style={{ fontSize: 18, fontWeight: 700, color: cfg.color }}>{pred.predicted_score}</span>
                    </div>
                    <div style={{ fontSize: 10, color: '#64748b', marginTop: 4 }}>Next Risk</div>
                    <div style={{ fontSize: 10, color: '#475569' }}>{pred.history_depth} samples</div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
