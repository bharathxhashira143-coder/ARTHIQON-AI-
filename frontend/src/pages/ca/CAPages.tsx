import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { CheckCircle2, Clock, History, ShieldCheck, XCircle } from 'lucide-react';
import { apiFetch } from '../../api/client';
import { useToast } from '../../components/ToastContext';
import { formatDateTime, formatINR, PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/UI';
import type { TaxCase } from '../../types';

export const CADashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    apiFetch('/api/ca/dashboard').then(setData);
  }, []);
  if (!data) return <SkeletonGrid count={4} />;

  return (
    <div>
      <PageHeader
        title="CA Review & Approval Workspace"
        subtitle="Explicit Chartered Accountant approval is required before any authorised filing workflow."
      />
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard title="Pending Approvals" value={data.stats.pending_approvals} icon={<Clock className="h-5 w-5" />} tone="amber" />
        <StatCard title="Returned for Changes" value={data.stats.changes_requested} icon={<XCircle className="h-5 w-5" />} tone="rose" />
        <StatCard title="Approved Cases" value={data.stats.approved_cases} icon={<CheckCircle2 className="h-5 w-5" />} tone="emerald" />
        <StatCard title="Total CA Decisions" value={data.stats.total_decisions} icon={<History className="h-5 w-5" />} tone="blue" />
      </div>

      <div className="aq-card p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="font-bold text-base">Cases Awaiting Your Approval</h2>
          <Link to="/ca/reviews" className="text-xs font-semibold text-blue-600 hover:underline">Open Full Queue</Link>
        </div>
        {data.pending_queue.length === 0 ? (
          <p className="text-sm text-slate-500">No pending cases right now.</p>
        ) : (
          <div className="space-y-3">
            {data.pending_queue.map((c: TaxCase) => (
              <div key={c.id} className="p-4 rounded-xl border border-slate-200 dark:border-navy-700 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <div className="font-mono text-xs text-slate-400">{c.case_number} • {c.assessment_year} • PAN: {c.customer_pan_masked}</div>
                  <div className="font-bold text-sm mt-0.5">{c.title}</div>
                  <div className="text-xs text-slate-500">Accountant: {c.assigned_accountant_name}</div>
                </div>
                <Link to={`/ca/reviews/${c.id}`} className="aq-btn-primary text-xs">
                  <ShieldCheck className="h-4 w-4" /> Review & Decide
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export const CAReviewsListPage: React.FC<{ mode?: string }> = ({ mode = 'pending_ca_review' }) => {
  const [rows, setRows] = useState<TaxCase[]>([]);
  const [filter, setFilter] = useState(mode);
  useEffect(() => {
    apiFetch<TaxCase[]>(`/api/ca/reviews?status=${filter}`).then(setRows);
  }, [filter]);

  return (
    <div>
      <PageHeader
        title="CA Review Queue"
        subtitle="Inspect accountant submissions, financial summaries, and AI-prepared workpapers."
        actions={
          <select value={filter} onChange={(e) => setFilter(e.target.value)} className="aq-input w-auto">
            <option value="pending_ca_review">Pending CA Review</option>
            <option value="changes_requested">Changes Requested</option>
            <option value="approved">Approved</option>
            <option value="all">All Cases</option>
          </select>
        }
      />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Case</th>
              <th className="py-3 px-4">Customer</th>
              <th className="py-3 px-4">Service</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {rows.map((c) => (
              <tr key={c.id}>
                <td className="py-3 px-4 font-mono text-xs font-bold">{c.case_number}</td>
                <td className="py-3 px-4"><div className="font-semibold">{c.customer_name}</div><div className="text-xs text-slate-400">{c.customer_pan_masked}</div></td>
                <td className="py-3 px-4 text-xs">{c.service_type} ({c.assessment_year})</td>
                <td className="py-3 px-4"><StatusBadge status={c.status} /></td>
                <td className="py-3 px-4 text-right"><Link to={`/ca/reviews/${c.id}`} className="aq-btn-secondary py-1.5 px-3 text-xs">Inspect</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const CAReviewDetailPage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { toast } = useToast();
  const [c, setC] = useState<TaxCase | null>(null);
  const [comments, setComments] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    apiFetch<TaxCase>(`/api/cases/${id}`).then(setC);
  }, [id]);

  const decide = async (decision: 'approved' | 'rejected' | 'returned_for_correction') => {
    if (!comments.trim()) {
      toast('Please enter review comments before submitting decision.', 'error');
      return;
    }
    setBusy(true);
    try {
      await apiFetch(`/api/ca/reviews/${id}/decision`, {
        method: 'POST',
        body: JSON.stringify({ decision, comments }),
      });
      toast(`Case marked as ${decision.replace(/_/g, ' ')}.`, 'success');
      navigate('/ca/history');
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  if (!c) return <SkeletonGrid count={3} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`CA Review — ${c.case_number}`}
        subtitle={`${c.customer_name} • ${c.service_type} • ${c.assessment_year} • PAN: ${c.customer_pan_masked}`}
        actions={<StatusBadge status={c.status} />}
      />

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-5">
          {(c.workpapers || []).map((w: any) => (
            <div key={w.id} className="aq-card p-6 space-y-3">
              <div className="flex justify-between items-center">
                <h2 className="font-bold text-base">{w.title}</h2>
                <StatusBadge status={w.status} />
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
                <div><span className="text-xs text-slate-400">Gross Salary</span><div className="font-bold">{formatINR(w.gross_salary)}</div></div>
                <div><span className="text-xs text-slate-400">Interest Income</span><div className="font-bold">{formatINR(w.interest_income)}</div></div>
                <div><span className="text-xs text-slate-400">Total Income</span><div className="font-bold">{formatINR(w.total_income)}</div></div>
                <div><span className="text-xs text-slate-400">TDS Claimed</span><div className="font-bold">{formatINR(w.tds_claimed)}</div></div>
                <div><span className="text-xs text-slate-400">New Regime Tax</span><div className="font-bold text-emerald-600">{formatINR(w.estimated_tax_new)}</div></div>
                <div><span className="text-xs text-slate-400">Old Regime Tax</span><div className="font-bold">{formatINR(w.estimated_tax_old)}</div></div>
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-300">{w.summary}</p>
              <p className="text-[11px] text-amber-700 dark:text-amber-300">{w.disclaimer}</p>
            </div>
          ))}
        </div>

        <div className="lg:col-span-5 aq-card p-6 h-fit space-y-4">
          <h2 className="font-bold text-base">Chartered Accountant Sign-Off</h2>
          <p className="text-xs text-slate-500">AI cannot approve or file returns. Your explicit decision is recorded immutably in the audit trail.</p>
          <div>
            <label className="aq-label">Review Comments (Mandatory)</label>
            <textarea rows={4} value={comments} onChange={(e) => setComments(e.target.value)} className="aq-input" placeholder="Record verification observations, corrections needed, or approval basis…" />
          </div>
          <div className="flex flex-col gap-2">
            <button disabled={busy} onClick={() => decide('approved')} className="aq-btn-primary bg-emerald-600 hover:bg-emerald-700">
              Approve Case
            </button>
            <button disabled={busy} onClick={() => decide('returned_for_correction')} className="aq-btn-secondary">
              Return for Corrections
            </button>
            <button disabled={busy} onClick={() => decide('rejected')} className="aq-btn-secondary text-rose-600 border-rose-200 dark:border-rose-900">
              Reject Case
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export const CAHistoryPage: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => {
    apiFetch('/api/ca/history').then(setRows);
  }, []);
  return (
    <div>
      <PageHeader title="CA Approval History" subtitle="Immutable history of Chartered Accountant review decisions." />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Case</th>
              <th className="py-3 px-4">Reviewer</th>
              <th className="py-3 px-4">Decision</th>
              <th className="py-3 px-4">Comments</th>
              <th className="py-3 px-4">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {rows.map((r) => (
              <tr key={r.id}>
                <td className="py-3 px-4 font-mono text-xs font-bold">{r.case_number}</td>
                <td className="py-3 px-4 text-xs">{r.reviewer_name}</td>
                <td className="py-3 px-4"><StatusBadge status={r.decision} /></td>
                <td className="py-3 px-4 text-xs">{r.comments}</td>
                <td className="py-3 px-4 text-xs text-slate-400">{formatDateTime(r.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
