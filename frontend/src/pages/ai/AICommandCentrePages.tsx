import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  Cpu,
  Play,
  RefreshCw,
  Server,
} from 'lucide-react';
import { apiFetch } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../components/ToastContext';
import { formatDateTime, Modal, PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/UI';
import type { AIAgent } from '../../types';

export const AICommandCentrePage: React.FC = () => {
  const { toast } = useToast();
  const [overview, setOverview] = useState<any>(null);
  const [executions, setExecutions] = useState<any[]>([]);
  const [cases, setCases] = useState<any[]>([]);
  const [selectedCase, setSelectedCase] = useState('');
  const [running, setRunning] = useState(false);

  const load = () => {
    apiFetch('/api/ai/overview').then(setOverview);
    apiFetch('/api/ai/executions?limit=40').then(setExecutions);
    apiFetch('/api/cases').then((rows) => {
      setCases(rows);
      if (!selectedCase && rows[0]) setSelectedCase(String(rows[0].id));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const runPipeline = async () => {
    if (!selectedCase) return;
    setRunning(true);
    try {
      const res = await apiFetch('/api/ai/pipeline/run', {
        method: 'POST',
        body: JSON.stringify({ case_id: Number(selectedCase) }),
      });
      toast(`Pipeline ${res.run_id} completed: ${res.status}`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setRunning(false);
    }
  };

  const retryExec = async (id: number) => {
    try {
      await apiFetch(`/api/ai/executions/${id}/retry`, { method: 'POST' });
      toast('Agent execution retried.', 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const markReviewed = async (id: number) => {
    await apiFetch(`/api/ai/executions/${id}/mark-reviewed`, { method: 'POST' });
    toast('Execution marked reviewed.', 'success');
    load();
  };

  if (!overview) return <SkeletonGrid count={4} />;
  const { stats, provider_status, workflow_nodes } = overview;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Command Centre"
        subtitle="Real-time orchestration monitoring for all 8 specialised AI agents."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <select value={selectedCase} onChange={(e) => setSelectedCase(e.target.value)} className="aq-input w-auto py-2">
              {cases.map((c) => (
                <option key={c.id} value={c.id}>{c.case_number} — {c.customer_name}</option>
              ))}
            </select>
            <button onClick={runPipeline} disabled={running} className="aq-btn-primary">
              <Play className="h-4 w-4" /> {running ? 'Orchestrating…' : 'Run Full Pipeline'}
            </button>
          </div>
        }
      />

      {/* Provider Status Banner */}
      <div className={`aq-card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-l-4 ${provider_status.online ? 'border-l-emerald-500' : 'border-l-amber-500'}`}>
        <div className="flex items-start gap-3">
          <Server className={`h-5 w-5 mt-0.5 ${provider_status.online ? 'text-emerald-600' : 'text-amber-600'}`} />
          <div>
            <div className="text-sm font-bold">
              AI Provider: {provider_status.provider.toUpperCase()} ({provider_status.configured_model}) —{' '}
              <span className={provider_status.online ? 'text-emerald-600' : 'text-amber-600'}>
                {provider_status.online ? 'CONNECTED' : 'DETERMINISTIC FALLBACK'}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">{provider_status.message}</p>
          </div>
        </div>
        <button onClick={load} className="aq-btn-secondary text-xs shrink-0"><RefreshCw className="h-3.5 w-3.5" /> Refresh</button>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Agents" value={stats.total_agents} subtitle={`${stats.idle_agents} idle • ${stats.disabled_agents} disabled`} icon={<Bot className="h-5 w-5" />} tone="violet" />
        <StatCard title="Tasks Processed" value={stats.tasks_processed} subtitle={`Avg ${stats.avg_processing_ms} ms`} icon={<Activity className="h-5 w-5" />} tone="blue" />
        <StatCard title="Pending Human Review" value={stats.pending_human_review} icon={<CheckCircle2 className="h-5 w-5" />} tone="amber" />
        <StatCard title="Failed Executions" value={stats.failed_executions} icon={<AlertTriangle className="h-5 w-5" />} tone="rose" />
      </div>

      {/* Interactive Workflow Visualization */}
      <div className="aq-card p-6">
        <h2 className="text-base font-bold mb-1">Live Orchestration Pipeline</h2>
        <p className="text-xs text-slate-500 mb-4">Reflects latest real backend execution status at each stage.</p>
        <div className="flex items-center gap-2 overflow-x-auto pb-2">
          {workflow_nodes.map((node: any, idx: number) => (
            <React.Fragment key={node.id}>
              <div
                className={`min-w-[140px] shrink-0 p-3.5 rounded-xl border text-center transition ${
                  node.kind === 'human'
                    ? 'bg-emerald-50/70 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800'
                    : node.status === 'failed'
                    ? 'bg-rose-50 border-rose-300 dark:bg-rose-950/30 dark:border-rose-800'
                    : node.status === 'awaiting_approval'
                    ? 'bg-amber-50 border-amber-300 dark:bg-amber-950/30 dark:border-amber-800'
                    : node.status === 'completed'
                    ? 'bg-blue-50 border-blue-200 dark:bg-blue-950/30 dark:border-blue-800'
                    : 'bg-slate-50 border-slate-200 dark:bg-navy-800 dark:border-navy-700'
                }`}
              >
                <div className="text-[10px] font-bold uppercase text-slate-400">{node.kind}</div>
                <div className="text-xs font-bold mt-1">{node.label}</div>
                <div className="mt-2"><StatusBadge status={node.status} /></div>
                {node.last_latency_ms > 0 && (
                  <div className="text-[10px] font-mono text-slate-400 mt-1">{node.last_latency_ms} ms</div>
                )}
              </div>
              {idx < workflow_nodes.length - 1 && (
                <ArrowRight className="h-4 w-4 text-slate-400 shrink-0" />
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* Execution Logs */}
      <div className="aq-card overflow-x-auto">
        <div className="px-6 py-4 border-b border-slate-200 dark:border-navy-700">
          <h2 className="font-bold text-base">Recent Agent Executions</h2>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Run ID</th>
              <th className="py-3 px-4">Agent</th>
              <th className="py-3 px-4">Mode</th>
              <th className="py-3 px-4">Latency</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Time</th>
              <th className="py-3 px-4 text-right">Controls</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {executions.map((e) => (
              <tr key={e.id}>
                <td className="py-3 px-4 font-mono text-xs">{e.run_id}</td>
                <td className="py-3 px-4 text-xs font-semibold">{e.agent_slug.replace(/_/g, ' ')}</td>
                <td className="py-3 px-4 text-xs">{e.engine_mode}</td>
                <td className="py-3 px-4 font-mono text-xs">{e.latency_ms} ms</td>
                <td className="py-3 px-4"><StatusBadge status={e.status} /></td>
                <td className="py-3 px-4 text-xs text-slate-400">{formatDateTime(e.created_at)}</td>
                <td className="py-3 px-4 text-right space-x-2">
                  {e.requires_human_review && !e.reviewed && (
                    <button onClick={() => markReviewed(e.id)} className="text-xs font-semibold text-emerald-600 hover:underline">Mark Reviewed</button>
                  )}
                  <button onClick={() => retryExec(e.id)} className="text-xs font-semibold text-blue-600 hover:underline">Retry</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const AIAgentsPage: React.FC = () => {
  const { user } = useAuth();
  const { toast } = useToast();
  const [agents, setAgents] = useState<AIAgent[]>([]);
  const [selected, setSelected] = useState<AIAgent | null>(null);
  const [testResult, setTestResult] = useState<any>(null);
  const canConfigure = user?.role === 'admin' || user?.role === 'super_admin';

  const load = () => apiFetch<AIAgent[]>('/api/ai/agents').then(setAgents);
  useEffect(() => {
    load();
  }, []);

  const toggle = async (a: AIAgent) => {
    try {
      await apiFetch(`/api/ai/agents/${a.slug}`, {
        method: 'PUT',
        body: JSON.stringify({ is_enabled: !a.is_enabled }),
      });
      toast(`${a.name} ${a.is_enabled ? 'disabled' : 'enabled'}.`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const testAgent = async (a: AIAgent) => {
    try {
      const res = await apiFetch('/api/ai/run', {
        method: 'POST',
        body: JSON.stringify({ agent_slug: a.slug, case_id: 1, query: 'Check status of my ITR-1 case.' }),
      });
      setTestResult({ agent: a.name, ...res });
      toast(`${a.name} executed (${res.latency_ms} ms).`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    try {
      await apiFetch(`/api/ai/agents/${selected.slug}`, {
        method: 'PUT',
        body: JSON.stringify({
          instructions: selected.instructions,
          prompt_version: selected.prompt_version,
          provider: selected.provider,
          model_name: selected.model_name,
          max_retries: selected.max_retries,
        }),
      });
      toast('Agent configuration saved.', 'success');
      setSelected(null);
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Multi-Agent AI Registry" subtitle="Inspect instructions, tools, permissions, prompt versions, and run live tests." />
      <div className="grid md:grid-cols-2 gap-5">
        {agents.map((a) => (
          <div key={a.slug} className="aq-card p-6 flex flex-col justify-between gap-4">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-violet-600">{a.short_code}</span>
                    <span className="text-[11px] text-slate-400">{a.prompt_version}</span>
                  </div>
                  <h3 className="text-base font-bold mt-0.5">{a.name}</h3>
                </div>
                <StatusBadge status={a.status} />
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-300 mt-2 leading-relaxed">{a.description}</p>
              <div className="flex flex-wrap gap-1.5 mt-3">
                {a.tools.map((t) => (
                  <span key={t} className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-navy-800 text-[10px] font-mono">{t}</span>
                ))}
              </div>
              <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t border-slate-100 dark:border-navy-800 text-xs">
                <div><span className="text-slate-400">Runs</span><div className="font-bold">{a.total_executions}</div></div>
                <div><span className="text-slate-400">Avg Latency</span><div className="font-bold">{a.avg_latency_ms} ms</div></div>
                <div><span className="text-slate-400">Model</span><div className="font-bold truncate">{a.provider}/{a.model_name}</div></div>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => testAgent(a)} className="aq-btn-primary py-1.5 px-3 text-xs"><Play className="h-3.5 w-3.5" /> Test Agent</button>
              {canConfigure && (
                <>
                  <button onClick={() => setSelected(a)} className="aq-btn-secondary py-1.5 px-3 text-xs"><Cpu className="h-3.5 w-3.5" /> Configure</button>
                  <button onClick={() => toggle(a)} className="aq-btn-secondary py-1.5 px-3 text-xs">{a.is_enabled ? 'Disable' : 'Enable'}</button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>

      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Configure ${selected?.name || ''}`}>
        {selected && (
          <form onSubmit={saveConfig} className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="aq-label">Provider</label>
                <select value={selected.provider} onChange={(e) => setSelected({ ...selected, provider: e.target.value })} className="aq-input">
                  <option value="ollama">ollama (Local)</option>
                  <option value="openai">openai (API)</option>
                </select>
              </div>
              <div>
                <label className="aq-label">Model Name</label>
                <input value={selected.model_name} onChange={(e) => setSelected({ ...selected, model_name: e.target.value })} className="aq-input" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div><label className="aq-label">Prompt Version</label><input value={selected.prompt_version} onChange={(e) => setSelected({ ...selected, prompt_version: e.target.value })} className="aq-input" /></div>
              <div><label className="aq-label">Max Retries</label><input type="number" value={selected.max_retries} onChange={(e) => setSelected({ ...selected, max_retries: Number(e.target.value) })} className="aq-input" /></div>
            </div>
            <div>
              <label className="aq-label">System Instructions</label>
              <textarea rows={4} value={selected.instructions} onChange={(e) => setSelected({ ...selected, instructions: e.target.value })} className="aq-input" />
            </div>
            <button type="submit" className="aq-btn-primary w-full">Save Configuration</button>
          </form>
        )}
      </Modal>

      <Modal open={!!testResult} onClose={() => setTestResult(null)} title={`Test Result — ${testResult?.agent || ''}`} wide>
        {testResult && (
          <div className="space-y-3 text-xs">
            <div className="flex gap-2 items-center">
              <StatusBadge status={testResult.status} />
              <span className="font-mono">Engine: {testResult.engine_mode}</span>
              <span className="font-mono">Latency: {testResult.latency_ms} ms</span>
            </div>
            <pre className="p-4 rounded-xl bg-navy-900 text-slate-100 overflow-x-auto text-[11px]">
              {JSON.stringify(testResult.output_summary, null, 2)}
            </pre>
          </div>
        )}
      </Modal>
    </div>
  );
};
