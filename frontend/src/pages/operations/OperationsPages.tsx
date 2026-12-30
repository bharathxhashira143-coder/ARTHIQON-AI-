import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Landmark,
  Plus,
  Search,
} from 'lucide-react';
import { apiFetch } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../components/ToastContext';
import {
  formatDate,
  formatDateTime,
  formatINR,
  Modal,
  PageHeader,
  SkeletonGrid,
  StatCard,
  StatusBadge,
} from '../../components/UI';

// ---------------------------------------------------------------------------
// 1. Dynamic Document Checklists
// ---------------------------------------------------------------------------
export const ChecklistsPage: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    apiFetch('/api/operations/checklists')
      .then(setRows)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonGrid count={3} />;
  return (
    <div className="space-y-6">
      <PageHeader
        title="Dynamic Document Checklists"
        subtitle="Versioned checklists configured by filing type and assessment year for automated missing-document tracking."
      />
      <div className="grid md:grid-cols-2 gap-5">
        {rows.map((tpl) => (
          <div key={tpl.id} className="aq-card p-6 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-xs font-mono aq-accent-text">{tpl.assessment_year} • v{tpl.version}</div>
                <h3 className="text-lg font-bold flex items-center gap-2 mt-0.5">
                  <ClipboardList className="h-4 w-4 aq-accent-text" />
                  {tpl.service_type}
                </h3>
              </div>
              <StatusBadge status={tpl.is_active ? 'active' : 'disabled'} />
            </div>
            <div className="divide-y divide-slate-100 dark:divide-navy-800 text-xs">
              {(tpl.items || []).map((item: any, idx: number) => (
                <div key={idx} className="py-2 flex items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-slate-400 mr-2">{item.code}</span>
                    <span className="font-semibold">{item.label}</span>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${item.required ? 'bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300' : 'bg-slate-100 text-slate-600 dark:bg-navy-800 dark:text-slate-300'}`}>
                    {item.required ? 'Required' : 'Optional'}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// 2. Government Tax Challans (Strictly Separate From Service Fees)
// ---------------------------------------------------------------------------
export const TaxChallansPage: React.FC = () => {
  const { user } = useAuth();
  const { toast } = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [cases, setCases] = useState<any[]>([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    case_id: '',
    challan_type: 'Self-Assessment Tax',
    assessment_year: 'AY 2026-27',
    bsr_code: '',
    cin_number: '',
    amount: '',
    status: 'pending',
    paid_date: '',
    notes: '',
  });

  const load = () => {
    apiFetch('/api/operations/challans').then(setRows);
    apiFetch('/api/cases').then(setCases).catch(() => {});
  };
  useEffect(() => {
    load();
  }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/operations/challans', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          case_id: form.case_id ? Number(form.case_id) : null,
          amount: Number(form.amount),
        }),
      });
      toast('Tax challan recorded (separate from firm service fees).', 'success');
      setOpen(false);
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const verify = async (id: number) => {
    try {
      await apiFetch(`/api/operations/challans/${id}`, {
        method: 'PUT',
        body: JSON.stringify({ status: 'verified' }),
      });
      toast('Challan verified.', 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const canVerify = user && ['accountant', 'ca', 'admin', 'operations_manager'].includes(user.role);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Government Tax Challans"
        subtitle="Track Advance Tax, Self-Assessment Tax, and Challan 280 payments — strictly separated from firm service fees."
        actions={
          <button onClick={() => setOpen(true)} className="aq-btn-primary">
            <Plus className="h-4 w-4" /> Record Challan
          </button>
        }
      />

      <div className="grid sm:grid-cols-3 gap-4">
        <StatCard title="Total Challans" value={rows.length} icon={<Landmark className="h-5 w-5" />} tone="blue" />
        <StatCard title="Verified Amount" value={formatINR(rows.filter((r) => r.status === 'verified').reduce((s, r) => s + r.amount, 0))} icon={<CheckCircle2 className="h-5 w-5" />} tone="emerald" />
        <StatCard title="Pending Verification" value={rows.filter((r) => r.status !== 'verified').length} icon={<AlertTriangle className="h-5 w-5" />} tone="amber" />
      </div>

      <div className="aq-card overflow-x-auto">
        <table className="aq-table">
          <thead>
            <tr>
              <th>Type</th>
              <th>AY</th>
              <th>BSR / CIN</th>
              <th>Amount</th>
              <th>Paid Date</th>
              <th>Status</th>
              {canVerify && <th className="text-right">Action</th>}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td className="font-semibold">{r.challan_type}</td>
                <td className="text-xs">{r.assessment_year}</td>
                <td className="font-mono text-xs">{r.bsr_code || '—'} / {r.cin_number || '—'}</td>
                <td className="font-bold">{formatINR(r.amount)}</td>
                <td className="text-xs">{r.paid_date ? formatDate(r.paid_date) : '—'}</td>
                <td><StatusBadge status={r.status} /></td>
                {canVerify && (
                  <td className="text-right">
                    {r.status !== 'verified' && (
                      <button onClick={() => verify(r.id)} className="aq-accent-text text-xs font-semibold hover:underline">
                        Mark Verified
                      </button>
                    )}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Record Government Tax Challan">
        <form onSubmit={create} className="space-y-4">
          <div>
            <label className="aq-label">Link to Case</label>
            <select value={form.case_id} onChange={(e) => setForm({ ...form, case_id: e.target.value })} className="aq-input">
              <option value="">None</option>
              {cases.map((c) => (
                <option key={c.id} value={c.id}>{c.case_number} — {c.service_type}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="aq-label">Challan Type</label>
              <select value={form.challan_type} onChange={(e) => setForm({ ...form, challan_type: e.target.value })} className="aq-input">
                <option>Self-Assessment Tax</option>
                <option>Advance Tax</option>
                <option>Regular Assessment</option>
              </select>
            </div>
            <div>
              <label className="aq-label">Amount (INR)</label>
              <input required type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} className="aq-input" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="aq-label">BSR Code</label><input value={form.bsr_code} onChange={(e) => setForm({ ...form, bsr_code: e.target.value })} className="aq-input" /></div>
            <div><label className="aq-label">CIN Number</label><input value={form.cin_number} onChange={(e) => setForm({ ...form, cin_number: e.target.value })} className="aq-input" /></div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="aq-label">Assessment Year</label><input value={form.assessment_year} onChange={(e) => setForm({ ...form, assessment_year: e.target.value })} className="aq-input" /></div>
            <div><label className="aq-label">Paid Date</label><input type="date" value={form.paid_date} onChange={(e) => setForm({ ...form, paid_date: e.target.value })} className="aq-input" /></div>
          </div>
          <button type="submit" className="aq-btn-primary w-full">Save Tax Challan</button>
        </form>
      </Modal>
    </div>
  );
};

// ---------------------------------------------------------------------------
// 3. Firm-Approved Knowledge Base (Grounded RAG Source)
// ---------------------------------------------------------------------------
export const KnowledgeBasePage: React.FC = () => {
  const { user } = useAuth();
  const { toast } = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ title: '', category: 'general', content: '', tags: '' });

  const load = () => apiFetch(`/api/operations/kb${search ? `?search=${encodeURIComponent(search)}` : ''}`).then(setRows);
  useEffect(() => {
    load();
  }, [search]);

  const canEdit = user && ['admin', 'support', 'operations_manager', 'ca', 'super_admin'].includes(user.role);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/operations/kb', {
        method: 'POST',
        body: JSON.stringify({
          title: form.title,
          category: form.category,
          content: form.content,
          tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean),
          is_approved: true,
        }),
      });
      toast('Knowledge base article saved.', 'success');
      setOpen(false);
      setForm({ title: '', category: 'general', content: '', tags: '' });
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Firm-Approved Knowledge Base"
        subtitle="Grounded source documents used by the Customer Intelligence Agent — AI cites only approved answers."
        actions={
          canEdit ? (
            <button onClick={() => setOpen(true)} className="aq-btn-primary">
              <Plus className="h-4 w-4" /> Add Article
            </button>
          ) : undefined
        }
      />
      <div className="relative max-w-md">
        <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
        <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search approved policies & FAQs…" className="aq-input pl-9" />
      </div>
      <div className="grid md:grid-cols-2 gap-5">
        {rows.map((a) => (
          <div key={a.id} className="aq-card p-6 space-y-2.5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-[11px] font-mono uppercase text-slate-400">{a.category} • v{a.version}</div>
                <h3 className="font-bold text-base flex items-center gap-2 mt-0.5"><BookOpen className="h-4 w-4 aq-accent-text" />{a.title}</h3>
              </div>
              <StatusBadge status={a.is_approved ? 'verified' : 'pending'} />
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{a.content}</p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {(a.tags || []).map((t: string) => (
                <span key={t} className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-navy-800 text-[10px] font-semibold text-slate-600 dark:text-slate-300">#{t}</span>
              ))}
            </div>
          </div>
        ))}
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Add Knowledge Base Article">
        <form onSubmit={create} className="space-y-4">
          <div><label className="aq-label">Title</label><input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="aq-input" /></div>
          <div>
            <label className="aq-label">Category</label>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="aq-input">
              <option value="general">General</option>
              <option value="documents">Documents</option>
              <option value="billing">Billing & Challans</option>
              <option value="workflow">Workflow</option>
              <option value="notice">Tax Notice</option>
              <option value="refund">Refunds</option>
            </select>
          </div>
          <div><label className="aq-label">Approved Content</label><textarea required rows={4} value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} className="aq-input" /></div>
          <div><label className="aq-label">Tags (comma separated)</label><input value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} className="aq-input" placeholder="itr-1, form 16, ais" /></div>
          <button type="submit" className="aq-btn-primary w-full">Save Article</button>
        </form>
      </Modal>
    </div>
  );
};

// ---------------------------------------------------------------------------
// 4. Human Exception & Escalation Queue
// ---------------------------------------------------------------------------
export const ExceptionQueuePage: React.FC = () => {
  const { user } = useAuth();
  const { toast } = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [filter, setFilter] = useState('');
  const [active, setActive] = useState<any | null>(null);
  const [notes, setNotes] = useState('');

  const load = () => apiFetch(`/api/operations/exceptions${filter ? `?status=${filter}` : ''}`).then(setRows);
  useEffect(() => {
    load();
  }, [filter]);

  const resolve = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!active) return;
    try {
      await apiFetch(`/api/operations/exceptions/${active.id}`, {
        method: 'PUT',
        body: JSON.stringify({ status: 'resolved', resolution_notes: notes }),
      });
      toast('Exception resolved and logged.', 'success');
      setActive(null);
      setNotes('');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const canResolve = user && user.role !== 'auditor';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Exception & Escalation Queue"
        subtitle="Human review queue for low AI confidence, unmatched identities, unreadable documents, complaints, and tax judgments."
        actions={
          <select value={filter} onChange={(e) => setFilter(e.target.value)} className="aq-input w-40">
            <option value="">All Status</option>
            <option value="open">Open</option>
            <option value="assigned">Assigned</option>
            <option value="resolved">Resolved</option>
          </select>
        }
      />

      <div className="grid sm:grid-cols-3 gap-4">
        <StatCard title="Open Exceptions" value={rows.filter((r) => r.status === 'open').length} icon={<AlertTriangle className="h-5 w-5" />} tone="rose" />
        <StatCard title="High / Urgent" value={rows.filter((r) => ['high', 'urgent'].includes(r.severity)).length} icon={<AlertTriangle className="h-5 w-5" />} tone="amber" />
        <StatCard title="Resolved" value={rows.filter((r) => r.status === 'resolved').length} icon={<CheckCircle2 className="h-5 w-5" />} tone="emerald" />
      </div>

      <div className="space-y-3">
        {rows.map((ex) => (
          <div key={ex.id} className="aq-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <StatusBadge status={ex.severity} />
                <StatusBadge status={ex.status} />
                <span className="font-mono text-slate-400">{ex.exception_type}</span>
                <span className="text-slate-400">• {formatDateTime(ex.created_at)}</span>
              </div>
              <div className="font-bold text-sm">{ex.title}</div>
              <p className="text-xs text-slate-600 dark:text-slate-300">{ex.reason}</p>
              {ex.resolution_notes && (
                <div className="text-xs text-emerald-700 dark:text-emerald-300 pt-1">Resolution: {ex.resolution_notes}</div>
              )}
            </div>
            {canResolve && ex.status !== 'resolved' && (
              <button onClick={() => setActive(ex)} className="aq-btn-secondary text-xs shrink-0">
                Resolve Task
              </button>
            )}
          </div>
        ))}
      </div>

      <Modal open={!!active} onClose={() => setActive(null)} title="Resolve Exception Task">
        <form onSubmit={resolve} className="space-y-4">
          <div className="text-sm font-semibold">{active?.title}</div>
          <div>
            <label className="aq-label">Resolution Notes</label>
            <textarea required rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} className="aq-input" placeholder="Document how this exception was verified or resolved…" />
          </div>
          <button type="submit" className="aq-btn-primary w-full">Mark Resolved</button>
        </form>
      </Modal>
    </div>
  );
};
