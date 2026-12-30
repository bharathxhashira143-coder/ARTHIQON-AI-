import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, Briefcase, HeadphonesIcon, Users } from 'lucide-react';
import { apiFetch } from '../../api/client';
import { useToast } from '../../components/ToastContext';
import { PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/UI';

export const SupportDashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    apiFetch('/api/support/dashboard').then(setData);
  }, []);
  if (!data) return <SkeletonGrid count={4} />;

  return (
    <div>
      <PageHeader title="Support Desk Dashboard" subtitle="Manage customer enquiries, document follow-ups, and AI-escalated tickets." />
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard title="Open Queries" value={data.stats.open_queries} icon={<HeadphonesIcon className="h-5 w-5" />} tone="blue" />
        <StatCard title="Escalated (Human Needed)" value={data.stats.escalated_queries} icon={<AlertTriangle className="h-5 w-5" />} tone="rose" />
        <StatCard title="Pending Doc Cases" value={data.stats.pending_doc_cases} icon={<Briefcase className="h-5 w-5" />} tone="amber" />
        <StatCard title="Total Customers" value={data.stats.total_customers} icon={<Users className="h-5 w-5" />} tone="emerald" />
      </div>
      <div className="aq-card p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="font-bold text-base">Recent Customer Queries</h2>
          <Link to="/support/queries" className="text-xs font-semibold text-blue-600 hover:underline">Manage All</Link>
        </div>
        <div className="space-y-2.5">
          {data.recent_queries.map((q: any) => (
            <div key={q.id} className="flex items-center justify-between p-3.5 rounded-xl bg-slate-50 dark:bg-navy-800/60">
              <div>
                <div className="text-xs font-mono text-slate-400">{q.ticket_number} • Intent: {q.detected_intent}</div>
                <div className="font-semibold text-sm">{q.subject}</div>
              </div>
              <StatusBadge status={q.status} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export const SupportQueriesPage: React.FC = () => {
  const { toast } = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [replies, setReplies] = useState<Record<number, string>>({});

  const load = () => apiFetch('/api/support/queries').then(setRows);
  useEffect(() => {
    load();
  }, []);

  const reply = async (id: number, status = 'resolved') => {
    try {
      await apiFetch(`/api/support/queries/${id}`, {
        method: 'PUT',
        body: JSON.stringify({ human_response: replies[id] || '', status }),
      });
      toast('Query updated.', 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div>
      <PageHeader title="Customer Queries" subtitle="Respond to enquiries and review Customer Intelligence Agent escalations." />
      <div className="space-y-4">
        {rows.map((q) => (
          <div key={q.id} className="aq-card p-5 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-xs font-mono text-slate-400">{q.ticket_number} • {q.customer_name} ({q.customer_email})</div>
                <div className="font-bold text-base mt-0.5">{q.subject}</div>
              </div>
              <div className="flex gap-2">
                {q.needs_human && <StatusBadge status="escalated" />}
                <StatusBadge status={q.status} />
              </div>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300">{q.message}</p>
            {q.ai_response && (
              <div className="p-3 rounded-xl bg-violet-50/70 dark:bg-violet-950/30 text-xs">
                <strong>AI Triage ({q.detected_intent}):</strong> {q.ai_response}
              </div>
            )}
            <div className="flex gap-2">
              <input
                value={replies[q.id] ?? q.human_response ?? ''}
                onChange={(e) => setReplies({ ...replies, [q.id]: e.target.value })}
                className="aq-input"
                placeholder="Write support executive response…"
              />
              <button onClick={() => reply(q.id, 'resolved')} className="aq-btn-primary shrink-0">Resolve</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const SupportCustomersPage: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => {
    apiFetch('/api/support/customers').then(setRows);
  }, []);

  return (
    <div>
      <PageHeader title="Customer Directory" subtitle="PAN values are masked for privacy." />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Code</th>
              <th className="py-3 px-4">Customer</th>
              <th className="py-3 px-4">PAN (Masked)</th>
              <th className="py-3 px-4">Type</th>
              <th className="py-3 px-4">City</th>
              <th className="py-3 px-4">Cases</th>
              <th className="py-3 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {rows.map((c) => (
              <tr key={c.id}>
                <td className="py-3 px-4 font-mono text-xs">{c.customer_code}</td>
                <td className="py-3 px-4"><div className="font-semibold">{c.full_name}</div><div className="text-xs text-slate-500">{c.email}</div></td>
                <td className="py-3 px-4 font-mono text-xs">{c.pan_masked}</td>
                <td className="py-3 px-4 text-xs">{c.taxpayer_type}</td>
                <td className="py-3 px-4 text-xs">{c.city || '—'}</td>
                <td className="py-3 px-4 text-xs font-semibold">{c.cases_count}</td>
                <td className="py-3 px-4"><StatusBadge status={c.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
