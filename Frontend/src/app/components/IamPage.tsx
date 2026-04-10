import React, { useEffect, useState } from 'react';
import { Shield, Plus, CheckCircle, XCircle, RefreshCw } from 'lucide-react';

interface Role {
  role: string;
  description: string;
  allowed_verbs: string[];
  blocked_verbs: string[];
  risk_ceiling: number;
}

interface AgentRole {
  agent_id: string;
  role: string;
  source: string;
  assigned_at?: string;
}

interface CheckResult {
  allowed: boolean;
  role: string;
  violation_reason: string;
  risk_ceiling: number;
  iam_block: boolean;
}

const roleColors: Record<string, string> = {
  data_reader:      '#74b9ff',
  data_writer:      '#55efc4',
  admin_agent:      '#ff4757',
  external_agent:   '#a29bfe',
  restricted_agent: '#ffeaa7',
  audit_agent:      '#fd79a8',
};

export default function IamPage() {
  const [roles, setRoles] = useState<Role[]>([]);
  const [agents, setAgents] = useState<AgentRole[]>([]);
  const [checkAgent, setCheckAgent] = useState('');
  const [checkAction, setCheckAction] = useState('');
  const [checkResult, setCheckResult] = useState<CheckResult | null>(null);
  const [assignAgent, setAssignAgent] = useState('');
  const [assignRole, setAssignRole] = useState('data_reader');
  const [assignMsg, setAssignMsg] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [rolesRes, agentsRes] = await Promise.all([
        fetch('/api/v1/iam/roles').then(r => r.json()),
        fetch('/api/v1/iam/agents').then(r => r.json()),
      ]);
      setRoles((rolesRes?.data ?? rolesRes).roles || []);
      setAgents((agentsRes?.data ?? agentsRes).agents || []);
    } catch (e) { console.error(e); } finally { setLoading(false); }
  };

  const handleCheck = async () => {
    if (!checkAgent || !checkAction) return;
    try {
      const res = await fetch('/api/v1/iam/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: checkAgent, action: checkAction }),
      });
      const json = await res.json();
      setCheckResult(json?.data ?? json);
    } catch (e) { console.error(e); }
  };

  const handleAssign = async () => {
    if (!assignAgent || !assignRole) return;
    try {
      const res = await fetch('/api/v1/iam/assign', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: assignAgent, role: assignRole }),
      });
      const json = await res.json();
      const data = json?.data ?? json;
      setAssignMsg(data.success ? `✓ ${assignAgent} assigned to ${assignRole}` : `Error: ${data.error}`);
      if (data.success) { fetchData(); setTimeout(() => setAssignMsg(''), 3000); }
    } catch (e) { console.error(e); }
  };

  useEffect(() => { fetchData(); }, []);

  return (
    <div style={{ padding: '32px', fontFamily: 'Inter, sans-serif', minHeight: '100vh' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 28 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: 'linear-gradient(135deg,#00b894,#00cec9)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Shield size={20} color="#fff" />
            </div>
            <h1 style={{ margin: 0, fontSize: 26, fontWeight: 700, color: '#e2e8f0' }}>Agent IAM & Role Management</h1>
          </div>
          <p style={{ margin: 0, color: '#64748b', fontSize: 14 }}>Role-based access control enforced before risk evaluation</p>
        </div>
        <button onClick={fetchData} style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(30,41,59,0.6)', color: '#94a3b8', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>
        {/* Role Registry */}
        <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
          <h3 style={{ margin: '0 0 16px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>🔐 Role Registry ({roles.length})</h3>
          {loading ? <div style={{ color: '#64748b' }}>Loading...</div> : roles.map((role, i) => (
            <div key={i} style={{ padding: '12px 14px', borderRadius: 10, border: '1px solid rgba(30,41,59,0.6)', marginBottom: 10, background: 'rgba(15,23,42,0.4)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                <span style={{ fontWeight: 600, fontSize: 13, color: roleColors[role.role] || '#a78bfa' }}>{role.role}</span>
                <span style={{ fontSize: 11, color: '#64748b', padding: '2px 8px', borderRadius: 6, background: 'rgba(30,41,59,0.7)' }}>ceiling: {role.risk_ceiling}</span>
              </div>
              <div style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>{role.description}</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                {(role.allowed_verbs[0] === 'ALL' ? ['ALL VERBS'] : role.allowed_verbs.slice(0, 6)).map(v => (
                  <span key={v} style={{ fontSize: 10, padding: '2px 6px', borderRadius: 4, background: 'rgba(46,213,115,0.1)', color: '#2ed573', border: '1px solid rgba(46,213,115,0.2)' }}>{v}</span>
                ))}
                {role.blocked_verbs.slice(0, 4).map(v => (
                  <span key={v} style={{ fontSize: 10, padding: '2px 6px', borderRadius: 4, background: 'rgba(255,71,87,0.1)', color: '#ff4757', border: '1px solid rgba(255,71,87,0.2)' }}>✗ {v}</span>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* Right column: Agent assignments + tools */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {/* Agent assignments */}
          <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
            <h3 style={{ margin: '0 0 14px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>👤 Agent Assignments ({agents.length})</h3>
            <div style={{ maxHeight: 200, overflowY: 'auto' }}>
              {agents.map((a, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid rgba(30,41,59,0.5)', alignItems: 'center' }}>
                  <span style={{ fontSize: 13, color: '#94a3b8' }}>{a.agent_id}</span>
                  <div style={{ display: 'flex', gap: 8 }}>
                    <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 6, background: `${roleColors[a.role] || '#a78bfa'}15`, color: roleColors[a.role] || '#a78bfa', border: `1px solid ${roleColors[a.role] || '#a78bfa'}40` }}>{a.role}</span>
                    <span style={{ fontSize: 10, color: '#475569' }}>{a.source}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Permission Checker */}
          <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
            <h3 style={{ margin: '0 0 14px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>🔍 Check Permission</h3>
            <input value={checkAgent} onChange={e => setCheckAgent(e.target.value)} placeholder="agent_id" style={{ width: '100%', marginBottom: 8, padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(15,23,42,0.7)', color: '#e2e8f0', fontSize: 13, boxSizing: 'border-box' }} />
            <input value={checkAction} onChange={e => setCheckAction(e.target.value)} placeholder="action to check..." style={{ width: '100%', marginBottom: 10, padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(15,23,42,0.7)', color: '#e2e8f0', fontSize: 13, boxSizing: 'border-box' }} onKeyDown={e => e.key === 'Enter' && handleCheck()} />
            <button onClick={handleCheck} style={{ padding: '8px 18px', borderRadius: 8, border: 'none', background: 'linear-gradient(135deg,#00b894,#00cec9)', color: '#fff', fontSize: 13, cursor: 'pointer' }}>Check Access</button>
            {checkResult && (
              <div style={{ marginTop: 12, padding: '12px 14px', borderRadius: 10, border: `1px solid ${checkResult.allowed ? 'rgba(46,213,115,0.35)' : 'rgba(255,71,87,0.35)'}`, background: checkResult.allowed ? 'rgba(46,213,115,0.08)' : 'rgba(255,71,87,0.08)' }}>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 6 }}>
                  {checkResult.allowed ? <CheckCircle size={16} color="#2ed573" /> : <XCircle size={16} color="#ff4757" />}
                  <span style={{ fontWeight: 600, fontSize: 13, color: checkResult.allowed ? '#2ed573' : '#ff4757' }}>{checkResult.allowed ? 'PERMITTED' : 'DENIED'}</span>
                  <span style={{ fontSize: 12, color: '#64748b' }}>Role: {checkResult.role}</span>
                </div>
                {checkResult.violation_reason && <div style={{ fontSize: 12, color: '#94a3b8' }}>{checkResult.violation_reason}</div>}
              </div>
            )}
          </div>

          {/* Assign Role */}
          <div style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(30,41,59,0.8)', borderRadius: 14, padding: '20px 22px' }}>
            <h3 style={{ margin: '0 0 14px', color: '#e2e8f0', fontSize: 15, fontWeight: 600 }}>
              <Plus size={15} style={{ marginRight: 6, verticalAlign: 'middle' }} />Assign Role
            </h3>
            <input value={assignAgent} onChange={e => setAssignAgent(e.target.value)} placeholder="agent_id" style={{ width: '100%', marginBottom: 8, padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(15,23,42,0.7)', color: '#e2e8f0', fontSize: 13, boxSizing: 'border-box' }} />
            <select value={assignRole} onChange={e => setAssignRole(e.target.value)} style={{ width: '100%', marginBottom: 10, padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(100,116,139,0.3)', background: 'rgba(15,23,42,0.7)', color: '#e2e8f0', fontSize: 13, boxSizing: 'border-box' }}>
              {roles.map(r => <option key={r.role} value={r.role}>{r.role}</option>)}
            </select>
            <button onClick={handleAssign} style={{ padding: '8px 18px', borderRadius: 8, border: 'none', background: 'linear-gradient(135deg,#a78bfa,#7c3aed)', color: '#fff', fontSize: 13, cursor: 'pointer' }}>Assign Role</button>
            {assignMsg && <div style={{ marginTop: 10, fontSize: 13, color: assignMsg.startsWith('✓') ? '#2ed573' : '#ff4757' }}>{assignMsg}</div>}
          </div>
        </div>
      </div>
    </div>
  );
}
