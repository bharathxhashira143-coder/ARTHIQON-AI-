import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  Bell,
  Briefcase,
  Camera,
  CheckCircle2,
  CreditCard,
  Download,
  Eye,
  FileText,
  HeadphonesIcon,
  KeyRound,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  Send,
  Shield,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react';
import { apiDownload, apiFetch, apiFetchBlobUrl, apiUrl } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { ACCENT_OPTIONS, useTheme } from '../../context/ThemeContext';
import { useToast } from '../../components/ToastContext';
import {
  EmptyState,
  formatDate,
  formatDateTime,
  formatINR,
  Modal,
  PageHeader,
  SkeletonGrid,
  StatCard,
  StatusBadge,
} from '../../components/UI';
import type { TaxCase } from '../../types';

// ---------------------------------------------------------------------------
// Customer Overview
// ---------------------------------------------------------------------------
export const CustomerDashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch('/api/customer/overview')
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) return <SkeletonGrid count={4} />;

  return (
    <div>
      <PageHeader
        title={`Welcome, ${data.welcome_name}`}
        subtitle={`Customer ID: ${data.customer_code} • Masked PAN: ${data.pan_masked} • ${data.current_assessment_year}`}
        actions={
          <>
            <Link to="/customer/upload" className="aq-btn-secondary">
              <Upload className="h-4 w-4" /> Upload Documents
            </Link>
            <Link to="/customer/cases" className="aq-btn-primary">
              <Plus className="h-4 w-4" /> New Service Request
            </Link>
          </>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard title="Active Cases" value={data.stats.active_cases} subtitle={`${data.stats.completed_cases} completed`} icon={<Briefcase className="h-5 w-5" />} tone="blue" />
        <StatCard title="Documents Uploaded" value={data.stats.documents_uploaded} subtitle="Encrypted & isolated" icon={<FileText className="h-5 w-5" />} tone="violet" />
        <StatCard title="Pending Clarifications" value={data.stats.pending_clarifications} subtitle="Needs your response" icon={<Bell className="h-5 w-5" />} tone="amber" />
        <StatCard title="Pending Fees" value={formatINR(data.stats.pending_payment_amount)} subtitle="Professional service fees" icon={<CreditCard className="h-5 w-5" />} tone="emerald" />
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 aq-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold">Recent Tax Cases</h2>
            <Link to="/customer/cases" className="text-xs font-semibold text-blue-600 hover:underline">View all</Link>
          </div>
          <div className="space-y-3">
            {data.recent_cases.length === 0 ? (
              <p className="text-sm text-slate-500">No cases yet. Create your first service request.</p>
            ) : (
              data.recent_cases.map((c: any) => (
                <Link
                  key={c.id}
                  to={`/customer/cases/${c.id}`}
                  className="block p-4 rounded-xl border border-slate-200/80 dark:border-navy-700 hover:border-blue-400 transition"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="text-xs font-mono text-slate-400">{c.case_number} • {c.assessment_year}</div>
                      <div className="font-semibold text-sm mt-0.5">{c.title}</div>
                      <div className="text-xs text-slate-500 mt-0.5">{c.service_type}</div>
                    </div>
                    <StatusBadge status={c.status} />
                  </div>
                  <div className="mt-3">
                    <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                      <span>Progress</span>
                      <span>{c.progress_percent}%</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-slate-100 dark:bg-navy-800 overflow-hidden">
                      <div className="h-full bg-blue-600 rounded-full" style={{ width: `${c.progress_percent}%` }} />
                    </div>
                  </div>
                </Link>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-5 aq-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold">Recent Notifications</h2>
            <Link to="/customer/notifications" className="text-xs font-semibold text-blue-600 hover:underline">See all</Link>
          </div>
          <div className="space-y-3">
            {data.recent_notifications.length === 0 ? (
              <p className="text-sm text-slate-500">All caught up.</p>
            ) : (
              data.recent_notifications.map((n: any) => (
                <div key={n.id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-navy-800/60 border border-slate-100 dark:border-navy-700/60">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold">{n.title}</span>
                    {!n.is_read && <span className="h-2 w-2 rounded-full bg-blue-600" />}
                  </div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{n.message}</p>
                  <p className="text-[10px] text-slate-400 mt-1">{formatDateTime(n.created_at)}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// My Cases
// ---------------------------------------------------------------------------
export const CustomerCasesPage: React.FC = () => {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [cases, setCases] = useState<TaxCase[]>([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    title: '',
    service_type: 'ITR-1 Filing',
    assessment_year: 'AY 2026-27',
    priority: 'medium',
    description: '',
  });

  const load = () => apiFetch<TaxCase[]>('/api/cases').then(setCases);
  useEffect(() => {
    load();
  }, []);

  const createCase = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await apiFetch<TaxCase>('/api/cases', {
        method: 'POST',
        body: JSON.stringify(form),
      });
      toast(`Service request ${created.case_number} created.`, 'success');
      setOpen(false);
      navigate(`/customer/cases/${created.id}`);
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div>
      <PageHeader
        title="My Cases"
        subtitle="Track filing requests, deadlines, clarifications, and CA approvals."
        actions={
          <button onClick={() => setOpen(true)} className="aq-btn-primary">
            <Plus className="h-4 w-4" /> New Service Request
          </button>
        }
      />

      {cases.length === 0 ? (
        <EmptyState title="No active cases" description="Start a new income-tax filing or advisory request." />
      ) : (
        <div className="aq-card overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
                <th className="py-3.5 px-4">Case ID</th>
                <th className="py-3.5 px-4">Title / Service</th>
                <th className="py-3.5 px-4">AY</th>
                <th className="py-3.5 px-4">Assigned</th>
                <th className="py-3.5 px-4">Status</th>
                <th className="py-3.5 px-4">Progress</th>
                <th className="py-3.5 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
              {cases.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50 dark:hover:bg-navy-800/50">
                  <td className="py-3.5 px-4 font-mono text-xs font-semibold">{c.case_number}</td>
                  <td className="py-3.5 px-4">
                    <div className="font-semibold">{c.title}</div>
                    <div className="text-xs text-slate-500">{c.service_type}</div>
                  </td>
                  <td className="py-3.5 px-4 text-xs">{c.assessment_year}</td>
                  <td className="py-3.5 px-4 text-xs">{c.assigned_accountant_name}</td>
                  <td className="py-3.5 px-4"><StatusBadge status={c.status} /></td>
                  <td className="py-3.5 px-4 text-xs font-semibold">{c.progress_percent}%</td>
                  <td className="py-3.5 px-4 text-right">
                    <Link to={`/customer/cases/${c.id}`} className="text-xs font-semibold text-blue-600 hover:underline">
                      View Details
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Create Service Request">
        <form onSubmit={createCase} className="space-y-4">
          <div>
            <label className="aq-label">Request Title</label>
            <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="aq-input" placeholder="e.g. ITR-1 Filing AY 2026-27" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="aq-label">Service Type</label>
              <select value={form.service_type} onChange={(e) => setForm({ ...form, service_type: e.target.value })} className="aq-input">
                <option>ITR-1 Filing</option>
                <option>ITR-2 Capital Gains</option>
                <option>ITR-3 Business</option>
                <option>ITR-4 Presumptive</option>
                <option>TDS Reconciliation</option>
                <option>Tax Notice Response</option>
              </select>
            </div>
            <div>
              <label className="aq-label">Assessment Year</label>
              <select value={form.assessment_year} onChange={(e) => setForm({ ...form, assessment_year: e.target.value })} className="aq-input">
                <option>AY 2026-27</option>
                <option>AY 2025-26</option>
                <option>AY 2024-25</option>
              </select>
            </div>
          </div>
          <div>
            <label className="aq-label">Notes / Details</label>
            <textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="aq-input" placeholder="Mention salary, capital gains, rent, or deductions..." />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="aq-btn-secondary">Cancel</button>
            <button type="submit" className="aq-btn-primary">Create Case</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Customer Case Detail
// ---------------------------------------------------------------------------
export const CustomerCaseDetailPage: React.FC = () => {
  const { id } = useParams();
  const { toast } = useToast();
  const [c, setC] = useState<TaxCase | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});

  const load = () => apiFetch<TaxCase>(`/api/cases/${id}`).then(setC);
  useEffect(() => {
    load();
  }, [id]);

  const respond = async (clarId: number) => {
    const text = answers[clarId]?.trim();
    if (!text) return;
    try {
      await apiFetch(`/api/cases/${id}/clarifications/${clarId}/respond`, {
        method: 'POST',
        body: JSON.stringify({ response: text }),
      });
      toast('Clarification response submitted.', 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  if (!c) return <SkeletonGrid count={3} />;

  return (
    <div>
      <PageHeader
        title={`${c.case_number} — ${c.title}`}
        subtitle={`${c.service_type} • ${c.assessment_year} • Assigned Accountant: ${c.assigned_accountant_name}`}
        actions={
          <>
            <StatusBadge status={c.status} />
            <Link to={`/customer/upload?case_id=${c.id}`} className="aq-btn-primary">
              <Upload className="h-4 w-4" /> Upload Document
            </Link>
          </>
        }
      />

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-6">
          <div className="aq-card p-6">
            <h2 className="text-base font-bold mb-3">Case Overview</h2>
            <p className="text-sm text-slate-600 dark:text-slate-300">{c.description || 'No description provided.'}</p>
            {c.ai_summary && (
              <div className="mt-4 p-4 rounded-xl bg-blue-50/60 dark:bg-blue-950/30 border border-blue-200/60 dark:border-blue-800/50">
                <div className="flex items-center gap-1.5 text-xs font-bold text-blue-700 dark:text-blue-300 uppercase">
                  <Sparkles className="h-3.5 w-3.5" /> AI Case Summary
                </div>
                <p className="text-sm mt-1 text-slate-700 dark:text-slate-200">{c.ai_summary}</p>
              </div>
            )}
          </div>

          <div className="aq-card p-6">
            <h2 className="text-base font-bold mb-3">Clarification Requests</h2>
            {(c.clarifications || []).length === 0 ? (
              <p className="text-sm text-slate-500">No pending clarification requests.</p>
            ) : (
              <div className="space-y-4">
                {(c.clarifications || []).map((cl: any) => (
                  <div key={cl.id} className="p-4 rounded-xl border border-slate-200 dark:border-navy-700">
                    <div className="flex justify-between items-center mb-1">
                      <span className="text-xs font-bold">{cl.requested_by_name}</span>
                      <StatusBadge status={cl.status} />
                    </div>
                    <p className="text-sm">{cl.question}</p>
                    {cl.response ? (
                      <p className="mt-2 text-xs text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 p-2.5 rounded-lg">
                        Your reply: {cl.response}
                      </p>
                    ) : (
                      <div className="mt-3 flex gap-2">
                        <input
                          value={answers[cl.id] || ''}
                          onChange={(e) => setAnswers({ ...answers, [cl.id]: e.target.value })}
                          className="aq-input"
                          placeholder="Write your response…"
                        />
                        <button onClick={() => respond(cl.id)} className="aq-btn-primary shrink-0">
                          <Send className="h-4 w-4" /> Reply
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="aq-card p-6">
            <h2 className="text-base font-bold mb-3">Uploaded Documents ({(c.documents || []).length})</h2>
            <div className="space-y-2.5">
              {(c.documents || []).map((d: any) => (
                <div key={d.id} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-navy-800/60">
                  <div>
                    <div className="text-sm font-semibold">{d.original_filename}</div>
                    <div className="text-xs text-slate-500">{d.category} • {Math.round(d.file_size_bytes / 1024)} KB</div>
                  </div>
                  <StatusBadge status={d.status} />
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="lg:col-span-5 aq-card p-6 h-fit">
          <h2 className="text-base font-bold mb-4">Case Timeline</h2>
          <div className="space-y-4 border-l-2 border-blue-200 dark:border-blue-900 pl-4 ml-2">
            {(c.timeline || []).map((t: any) => (
              <div key={t.id} className="relative">
                <span className="absolute -left-[22px] top-1 h-2.5 w-2.5 rounded-full bg-blue-600" />
                <div className="text-xs font-bold">{t.actor_name} <span className="font-normal text-slate-400">({t.actor_role})</span></div>
                <p className="text-sm text-slate-600 dark:text-slate-300 mt-0.5">{t.message}</p>
                <div className="text-[10px] text-slate-400 mt-0.5">{formatDateTime(t.created_at)}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Customer Documents & Upload
// ---------------------------------------------------------------------------
export const CustomerDocumentsPage: React.FC = () => {
  const [docs, setDocs] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [sortBy, setSortBy] = useState<'newest' | 'name' | 'size'>('newest');
  const [previewDoc, setPreviewDoc] = useState<any | null>(null);
  const [previewData, setPreviewData] = useState<{ url: string; contentType: string; textPreview?: string } | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [renameDoc, setRenameDoc] = useState<any | null>(null);
  const [renameForm, setRenameForm] = useState({ original_filename: '', category: 'Other' });
  const { toast } = useToast();

  const load = () => apiFetch('/api/documents').then(setDocs);
  useEffect(() => {
    load();
  }, []);

  const closePreview = () => {
    if (previewData?.url) URL.revokeObjectURL(previewData.url);
    setPreviewData(null);
    setPreviewDoc(null);
  };

  const openPreview = async (d: any) => {
    setPreviewDoc(d);
    setPreviewLoading(true);
    try {
      const res = await apiFetchBlobUrl(`/api/documents/${d.id}/preview`);
      setPreviewData(res);
    } catch (err: any) {
      toast(err.message, 'error');
      setPreviewDoc(null);
    } finally {
      setPreviewLoading(false);
    }
  };

  const download = async (d: any) => {
    try {
      await apiDownload(`/api/documents/${d.id}/download`, d.original_filename);
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const saveRename = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!renameDoc) return;
    try {
      await apiFetch(`/api/documents/${renameDoc.id}`, {
        method: 'PUT',
        body: JSON.stringify(renameForm),
      });
      toast('Document updated.', 'success');
      setRenameDoc(null);
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const handleReplace = async (docId: number, file: File) => {
    try {
      const fd = new FormData();
      fd.append('file', file);
      await apiFetch(`/api/documents/${docId}/replace`, { method: 'POST', body: fd });
      toast('Document replaced and re-processed.', 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const handleDelete = async (d: any) => {
    if (!confirm(`Delete "${d.original_filename}"?`)) return;
    try {
      await apiFetch(`/api/documents/${d.id}`, { method: 'DELETE' });
      toast('Document deleted.', 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const categories = Array.from(new Set(docs.map((d) => d.category))).sort();
  const filtered = docs
    .filter((d) => {
      if (categoryFilter && d.category !== categoryFilter) return false;
      if (search && !`${d.original_filename} ${d.category} ${d.case_number || ''}`.toLowerCase().includes(search.toLowerCase())) return false;
      return true;
    })
    .sort((a, b) => {
      if (sortBy === 'name') return a.original_filename.localeCompare(b.original_filename);
      if (sortBy === 'size') return (b.file_size_bytes || 0) - (a.file_size_bytes || 0);
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });

  return (
    <div>
      <PageHeader
        title="My Documents"
        subtitle="Encrypted private vault with authenticated preview, versioning, rename, replace, and AI extraction status."
        actions={<Link to="/customer/upload" className="aq-btn-primary"><Upload className="h-4 w-4" /> Upload New</Link>}
      />

      <div className="aq-card p-4 mb-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search filename, category, or case number…"
            className="aq-input pl-9"
          />
        </div>
        <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="aq-input sm:w-48">
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <select value={sortBy} onChange={(e) => setSortBy(e.target.value as any)} className="aq-input sm:w-40">
          <option value="newest">Sort: Newest</option>
          <option value="name">Sort: Name</option>
          <option value="size">Sort: Size</option>
        </select>
      </div>

      <div className="aq-card overflow-x-auto">
        <table className="aq-table">
          <thead>
            <tr>
              <th>Filename</th>
              <th>Category</th>
              <th>Case</th>
              <th>AY / Ver</th>
              <th>Status</th>
              <th>AI Conf.</th>
              <th className="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={7} className="text-center text-slate-500 py-8">No matching documents found.</td>
              </tr>
            ) : (
              filtered.map((d) => (
                <tr key={d.id}>
                  <td className="font-semibold">
                    <div>{d.original_filename}</div>
                    <div className="text-[11px] font-normal text-slate-400">
                      {Math.max(1, Math.round((d.file_size_bytes || 0) / 1024))} KB • {formatDate(d.created_at)}
                      {d.is_duplicate && <span className="ml-2 text-[10px] px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold">Duplicate</span>}
                    </div>
                  </td>
                  <td className="text-xs">{d.category}</td>
                  <td className="font-mono text-xs">{d.case_number || '—'}</td>
                  <td className="text-xs">{d.assessment_year} <span className="text-slate-400">v{d.version || 1}</span></td>
                  <td><StatusBadge status={d.status} /></td>
                  <td className="text-xs">{d.extraction ? `${Math.round(d.extraction.confidence * 100)}%` : '—'}</td>
                  <td className="text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button onClick={() => openPreview(d)} title="Preview" className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800 aq-accent-text">
                        <Eye className="h-3.5 w-3.5" />
                      </button>
                      <button onClick={() => download(d)} title="Download" className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800 text-slate-600 dark:text-slate-300">
                        <Download className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => {
                          setRenameDoc(d);
                          setRenameForm({ original_filename: d.original_filename, category: d.category });
                        }}
                        title="Rename / Re-categorize"
                        className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800 text-slate-600 dark:text-slate-300"
                      >
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                      {d.status !== 'verified' && (
                        <>
                          <label title="Replace File" className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800 text-slate-600 dark:text-slate-300 cursor-pointer">
                            <RefreshCw className="h-3.5 w-3.5" />
                            <input
                              type="file"
                              className="hidden"
                              onChange={(e) => {
                                const f = e.target.files?.[0];
                                if (f) handleReplace(d.id, f);
                                e.target.value = '';
                              }}
                            />
                          </label>
                          <button onClick={() => handleDelete(d)} title="Delete" className="p-1.5 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 text-rose-600">
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Authenticated Preview Modal */}
      <Modal open={!!previewDoc} onClose={closePreview} title={previewDoc ? `Preview — ${previewDoc.original_filename}` : 'Preview'} xlarge>
        {previewLoading ? (
          <div className="py-12 text-center text-sm text-slate-500">Loading encrypted preview…</div>
        ) : previewData ? (
          <div className="space-y-4">
            {previewData.contentType.startsWith('image/') && (
              <img src={previewData.url} alt={previewDoc?.original_filename} className="max-h-[65vh] mx-auto rounded-xl border border-slate-200 dark:border-navy-700" />
            )}
            {previewData.contentType === 'application/pdf' && (
              <iframe src={previewData.url} title={previewDoc?.original_filename} className="w-full h-[65vh] rounded-xl border border-slate-200 dark:border-navy-700" />
            )}
            {previewData.textPreview !== undefined && !previewData.contentType.startsWith('image/') && previewData.contentType !== 'application/pdf' && (
              <pre className="p-4 rounded-xl bg-slate-900 text-slate-100 text-xs overflow-auto max-h-[60vh] whitespace-pre-wrap">{previewData.textPreview}</pre>
            )}
            {!previewData.contentType.startsWith('image/') && previewData.contentType !== 'application/pdf' && previewData.textPreview === undefined && (
              <div className="text-center py-8 text-sm text-slate-500">
                Inline preview is not available for {previewData.contentType}. Please download the file to inspect it.
              </div>
            )}
            {previewDoc?.extraction && (
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-navy-800/70 text-xs space-y-1.5">
                <div className="font-bold">AI Extraction Summary ({previewDoc.extraction.detected_doc_type} • {Math.round(previewDoc.extraction.confidence * 100)}%)</div>
                <p className="text-slate-600 dark:text-slate-300">{previewDoc.extraction.summary}</p>
              </div>
            )}
          </div>
        ) : null}
      </Modal>

      {/* Rename Modal */}
      <Modal open={!!renameDoc} onClose={() => setRenameDoc(null)} title="Rename / Re-categorize Document">
        <form onSubmit={saveRename} className="space-y-4">
          <div>
            <label className="aq-label">Filename</label>
            <input required value={renameForm.original_filename} onChange={(e) => setRenameForm({ ...renameForm, original_filename: e.target.value })} className="aq-input" />
          </div>
          <div>
            <label className="aq-label">Category</label>
            <select value={renameForm.category} onChange={(e) => setRenameForm({ ...renameForm, category: e.target.value })} className="aq-input">
              <option>Form 16</option><option>AIS</option><option>Form 26AS</option><option>Bank Statement</option>
              <option>Rent Receipt</option><option>Investment Proof</option><option>Donation Receipt</option>
              <option>Capital Gains</option><option>Tax Challan</option><option>Other</option>
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setRenameDoc(null)} className="aq-btn-secondary">Cancel</button>
            <button type="submit" className="aq-btn-primary">Save Changes</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const CustomerUploadPage: React.FC = () => {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [cases, setCases] = useState<TaxCase[]>([]);
  const [caseId, setCaseId] = useState('');
  const [category, setCategory] = useState('Form 16');
  const [ay, setAy] = useState('AY 2026-27');
  const [files, setFiles] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    apiFetch<TaxCase[]>('/api/cases').then((rows) => {
      setCases(rows);
      const qCase = new URLSearchParams(window.location.search).get('case_id');
      if (qCase) setCaseId(qCase);
      else if (rows[0]) setCaseId(String(rows[0].id));
    });
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (files.length === 0) {
      toast('Please select at least one document.', 'error');
      return;
    }
    setBusy(true);
    try {
      const fd = new FormData();
      files.forEach((f) => fd.append('files', f));
      if (caseId) fd.append('case_id', caseId);
      fd.append('category', category);
      fd.append('assessment_year', ay);
      fd.append('auto_process', 'true');
      const res = await apiFetch('/api/documents/upload', { method: 'POST', body: fd });
      toast(`Uploaded & AI-processed ${res.count} document(s).`, 'success');
      navigate('/customer/documents');
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Upload Documents"
        subtitle="Drag & drop Form 16, AIS, Form 26AS, Bank Statements, Rent Receipts, Capital Gains, or Tax Challans."
      />
      <form onSubmit={submit} className="aq-card p-6 max-w-3xl space-y-5">
        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <label className="aq-label">Link to Case</label>
            <select value={caseId} onChange={(e) => setCaseId(e.target.value)} className="aq-input">
              {cases.map((c) => (
                <option key={c.id} value={c.id}>{c.case_number} — {c.service_type}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="aq-label">Document Category</label>
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="aq-input">
              <option>Form 16</option>
              <option>AIS</option>
              <option>Form 26AS</option>
              <option>Bank Statement</option>
              <option>Rent Receipt</option>
              <option>Investment Proof</option>
              <option>Donation Receipt</option>
              <option>Capital Gains</option>
              <option>Tax Challan</option>
              <option>Other</option>
            </select>
          </div>
          <div>
            <label className="aq-label">Assessment Year</label>
            <select value={ay} onChange={(e) => setAy(e.target.value)} className="aq-input">
              <option>AY 2026-27</option>
              <option>AY 2025-26</option>
              <option>AY 2024-25</option>
            </select>
          </div>
        </div>

        <label
          className="block border-2 border-dashed border-slate-300 dark:border-navy-600 rounded-2xl p-10 text-center hover:border-blue-500 transition cursor-pointer bg-slate-50/70 dark:bg-navy-800/40"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            setFiles(Array.from(e.dataTransfer.files));
          }}
        >
          <input
            type="file"
            multiple
            accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx,.csv,.xlsx,.xls,.txt,.json"
            className="hidden"
            onChange={(e) => setFiles(Array.from(e.target.files || []))}
          />
          <Upload className="h-9 w-9 text-blue-600 mx-auto mb-3" />
          <p className="text-sm font-semibold">Drag & drop files here, or click to browse</p>
          <p className="text-xs text-slate-500 mt-1">PDF, DOC/DOCX, Excel, CSV, TXT, JSON, PNG/JPG/WEBP (max 15 MB each)</p>
        </label>

        {files.length > 0 && (
          <div className="space-y-2">
            {files.map((f, idx) => (
              <div key={idx} className="flex items-center justify-between px-3.5 py-2 rounded-xl bg-blue-50/60 dark:bg-blue-950/30 text-xs">
                <span className="font-semibold">{f.name}</span>
                <span className="text-slate-500">{Math.round(f.size / 1024)} KB</span>
              </div>
            ))}
          </div>
        )}

        <div className="flex justify-end gap-2">
          <button type="submit" disabled={busy} className="aq-btn-primary">
            {busy ? 'Uploading & Analyzing…' : 'Upload & Run Document Intelligence'}
          </button>
        </div>
      </form>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Customer Support (AI Customer Intelligence Agent)
// ---------------------------------------------------------------------------
export const CustomerSupportPage: React.FC = () => {
  const { toast } = useToast();
  const [queries, setQueries] = useState<any[]>([]);
  const [form, setForm] = useState({ subject: '', message: '', category: 'general' });
  const [busy, setBusy] = useState(false);

  const load = () => apiFetch('/api/customer/support').then(setQueries);
  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await apiFetch('/api/customer/support', { method: 'POST', body: JSON.stringify(form) });
      toast(`Ticket ${res.ticket_number} handled by Customer Intelligence Agent.`, 'success');
      setForm({ subject: '', message: '', category: 'general' });
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <PageHeader title="AI Support & Queries" subtitle="Instant routing powered by the Customer Intelligence Agent with human executive escalation." />
      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={submit} className="lg:col-span-5 aq-card p-6 space-y-4 h-fit">
          <div className="flex items-center gap-2 text-sm font-bold text-blue-600"><HeadphonesIcon className="h-4 w-4" /> Ask Support / AI Assistant</div>
          <div>
            <label className="aq-label">Subject</label>
            <input required value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="aq-input" placeholder="e.g. Status of Form 16 verification" />
          </div>
          <div>
            <label className="aq-label">Category</label>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="aq-input">
              <option value="general">General Enquiry</option>
              <option value="documents">Documents</option>
              <option value="case_status">Case Status</option>
              <option value="billing">Payments & Fees</option>
              <option value="notice">Tax Notice (Human CA)</option>
            </select>
          </div>
          <div>
            <label className="aq-label">Message</label>
            <textarea required rows={4} value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} className="aq-input" placeholder="Describe your question…" />
          </div>
          <button type="submit" disabled={busy} className="aq-btn-primary w-full">{busy ? 'Routing…' : 'Submit Query'}</button>
        </form>

        <div className="lg:col-span-7 space-y-4">
          {queries.map((q) => (
            <div key={q.id} className="aq-card p-5 space-y-2.5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-xs font-mono text-slate-400">{q.ticket_number} • Intent: {q.detected_intent || 'general'}</div>
                  <div className="font-bold text-sm mt-0.5">{q.subject}</div>
                </div>
                <StatusBadge status={q.status} />
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-300">{q.message}</p>
              {q.ai_response && (
                <div className="p-3 rounded-xl bg-violet-50/70 dark:bg-violet-950/30 border border-violet-200/70 dark:border-violet-800/50 text-xs">
                  <span className="font-bold text-violet-700 dark:text-violet-300">Customer Intelligence Agent: </span>
                  {q.ai_response}
                </div>
              )}
              {q.human_response && (
                <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200/70 dark:border-emerald-800/50 text-xs">
                  <span className="font-bold text-emerald-700 dark:text-emerald-300">Support Executive: </span>
                  {q.human_response}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Notifications, Payments, Profile, Settings
// ---------------------------------------------------------------------------
export const CustomerNotificationsPage: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const load = () => apiFetch('/api/customer/notifications').then(setItems);
  useEffect(() => {
    load();
  }, []);

  const readAll = async () => {
    await apiFetch('/api/customer/notifications/read-all', { method: 'POST' });
    load();
  };

  return (
    <div>
      <PageHeader
        title="Notification Centre"
        subtitle="Alerts, missing-document reminders, and CA approval updates."
        actions={<button onClick={readAll} className="aq-btn-secondary">Mark All Read</button>}
      />
      <div className="space-y-3">
        {items.map((n) => (
          <div key={n.id} className={`aq-card p-4 flex items-start justify-between gap-4 ${n.is_read ? 'opacity-75' : 'border-l-4 border-l-blue-600'}`}>
            <div>
              <div className="font-bold text-sm">{n.title}</div>
              <p className="text-sm text-slate-600 dark:text-slate-300 mt-0.5">{n.message}</p>
              <div className="text-[11px] text-slate-400 mt-1">{n.channel.toUpperCase()} • {n.delivery_status} • {formatDateTime(n.created_at)}</div>
            </div>
            <StatusBadge status={n.category} />
          </div>
        ))}
      </div>
    </div>
  );
};

export const CustomerPaymentsPage: React.FC = () => {
  const { toast } = useToast();
  const [data, setData] = useState<any>(null);
  const load = () => apiFetch('/api/customer/payments').then(setData);
  useEffect(() => {
    load();
  }, []);

  const pay = async (invoiceId: number, amount: number) => {
    try {
      const res = await apiFetch('/api/customer/payments/pay', {
        method: 'POST',
        body: JSON.stringify({ invoice_id: invoiceId, amount, method: 'UPI (Test Mode)' }),
      });
      toast(`${res.message} Receipt: ${res.receipt_number}`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  if (!data) return <SkeletonGrid count={2} />;

  return (
    <div>
      <PageHeader
        title="Payments & Invoices"
        subtitle={`Gateway Mode: ${data.payment_mode.toUpperCase()} • Professional service fees only.`}
      />
      <div className="aq-card p-4 mb-6 bg-amber-50/70 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200 flex items-center gap-2">
        <Shield className="h-4 w-4 shrink-0" />
        <span>{data.separation_note}</span>
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="aq-card p-6">
          <h2 className="font-bold text-base mb-4">Invoices</h2>
          <div className="space-y-3">
            {data.invoices.map((i: any) => (
              <div key={i.id} className="p-4 rounded-xl border border-slate-200 dark:border-navy-700 flex items-center justify-between gap-3">
                <div>
                  <div className="font-mono text-xs text-slate-400">{i.invoice_number}</div>
                  <div className="font-semibold text-sm">{i.description}</div>
                  <div className="text-xs text-slate-500 mt-0.5">Total: <strong>{formatINR(i.total_amount)}</strong> (incl. GST {formatINR(i.gst_amount)})</div>
                </div>
                <div className="text-right space-y-1.5">
                  <StatusBadge status={i.status} />
                  {i.status !== 'paid' && (
                    <button onClick={() => pay(i.id, i.total_amount)} className="aq-btn-primary text-xs py-1.5 px-3 block">
                      Pay (Test)
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="aq-card p-6">
          <h2 className="font-bold text-base mb-4">Payment Receipts</h2>
          <div className="space-y-3">
            {data.payments.map((p: any) => (
              <div key={p.id} className="p-4 rounded-xl bg-slate-50 dark:bg-navy-800/60 flex items-center justify-between">
                <div>
                  <div className="font-mono text-xs font-bold">{p.receipt_number}</div>
                  <div className="text-xs text-slate-500">{p.method} • {formatDate(p.paid_at)}</div>
                </div>
                <div className="text-right">
                  <div className="font-bold text-sm text-emerald-600">{formatINR(p.amount)}</div>
                  <StatusBadge status={p.status} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export const CustomerProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { toast } = useToast();
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    city: user?.customer?.city || '',
    state: user?.customer?.state || '',
    employer_name: user?.customer?.employer_name || '',
    preferred_regime: user?.customer?.preferred_regime || 'new',
  });
  const [pwd, setPwd] = useState({ current_password: '', new_password: '' });
  const [avatarBust, setAvatarBust] = useState(0);
  const [hasAvatar, setHasAvatar] = useState(true);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/auth/profile', { method: 'PUT', body: JSON.stringify(form) });
      await refreshUser();
      toast('Profile updated.', 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const uploadAvatar = async (file: File) => {
    try {
      const fd = new FormData();
      fd.append('file', file);
      await apiFetch('/api/auth/avatar', { method: 'POST', body: fd });
      setHasAvatar(true);
      setAvatarBust(Date.now());
      toast('Profile image uploaded.', 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const changePwd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/auth/change-password', { method: 'POST', body: JSON.stringify(pwd) });
      setPwd({ current_password: '', new_password: '' });
      toast('Password changed successfully.', 'success');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="My Profile" subtitle={`Masked PAN: ${user?.customer?.pan_masked || 'Not Provided'} • Customer ID: ${user?.customer?.customer_code || ''}`} />

      <div className="aq-card p-6 max-w-2xl flex items-center gap-5">
        <div className="h-16 w-16 rounded-2xl bg-gradient-to-br from-navy-900 to-blue-600 text-white font-bold text-lg flex items-center justify-center overflow-hidden shrink-0">
          {user && hasAvatar ? (
            <img
              src={`${apiUrl(`/api/auth/avatar/${user.id}`)}?t=${avatarBust}`}
              alt={user.full_name}
              className="h-full w-full object-cover"
              onError={() => setHasAvatar(false)}
            />
          ) : (
            user?.avatar_initials
          )}
        </div>
        <div className="flex-1 min-w-0">
          <div className="font-bold text-base">{user?.full_name}</div>
          <div className="text-xs text-slate-500">{user?.email}</div>
        </div>
        <label className="aq-btn-secondary cursor-pointer text-xs">
          <Camera className="h-4 w-4" /> Upload Photo
          <input
            type="file"
            accept=".png,.jpg,.jpeg,.webp"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) uploadAvatar(f);
              e.target.value = '';
            }}
          />
        </label>
      </div>

      <form onSubmit={save} className="aq-card p-6 max-w-2xl space-y-4">
        <h2 className="font-bold text-base">Personal & Tax Details</h2>
        <div className="grid sm:grid-cols-2 gap-4">
          <div><label className="aq-label">Full Name</label><input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="aq-input" /></div>
          <div><label className="aq-label">Phone</label><input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="aq-input" /></div>
          <div><label className="aq-label">City</label><input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} className="aq-input" /></div>
          <div><label className="aq-label">State</label><input value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="aq-input" /></div>
          <div><label className="aq-label">Employer Name</label><input value={form.employer_name} onChange={(e) => setForm({ ...form, employer_name: e.target.value })} className="aq-input" /></div>
          <div>
            <label className="aq-label">Preferred Tax Regime</label>
            <select value={form.preferred_regime} onChange={(e) => setForm({ ...form, preferred_regime: e.target.value })} className="aq-input">
              <option value="new">New Tax Regime</option>
              <option value="old">Old Tax Regime</option>
            </select>
          </div>
        </div>
        <button type="submit" className="aq-btn-primary">Save Profile</button>
      </form>

      <form onSubmit={changePwd} className="aq-card p-6 max-w-2xl space-y-4">
        <div className="flex items-center gap-2 font-bold text-base"><KeyRound className="h-4 w-4 aq-accent-text" /> Change Password</div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div><label className="aq-label">Current Password</label><input type="password" required value={pwd.current_password} onChange={(e) => setPwd({ ...pwd, current_password: e.target.value })} className="aq-input" /></div>
          <div><label className="aq-label">New Password</label><input type="password" required minLength={6} value={pwd.new_password} onChange={(e) => setPwd({ ...pwd, new_password: e.target.value })} className="aq-input" /></div>
        </div>
        <button type="submit" className="aq-btn-secondary">Update Password</button>
      </form>
    </div>
  );
};

export const CustomerSettingsPage: React.FC = () => {
  const { theme, setTheme, accent, setAccent } = useTheme();
  const [history, setHistory] = useState<any[]>([]);
  useEffect(() => {
    apiFetch('/api/auth/login-history').then(setHistory).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader title="Workspace Settings" subtitle="Customize appearance across 3 theme modes & 8 accent colors, and review sign-in history." />
      <div className="aq-card p-6 max-w-2xl space-y-5">
        <div>
          <label className="aq-label">Theme Mode</label>
          <div className="flex gap-2">
            {(['light', 'dark', 'system'] as const).map((t) => (
              <button key={t} onClick={() => setTheme(t)} className={theme === t ? 'aq-btn-primary capitalize' : 'aq-btn-secondary capitalize'}>{t}</button>
            ))}
          </div>
        </div>
        <div>
          <label className="aq-label">Accent Color (8 Enterprise Palettes)</label>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {ACCENT_OPTIONS.map((opt) => (
              <button
                key={opt.key}
                onClick={() => setAccent(opt.key)}
                className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold border transition ${
                  accent === opt.key ? 'border-transparent aq-accent-bg' : 'border-slate-200 dark:border-navy-700 hover:bg-slate-50 dark:hover:bg-navy-800'
                }`}
              >
                <span className={`h-3 w-3 rounded-full ${opt.swatch} ring-1 ring-white/60 shrink-0`} />
                <span className="truncate">{opt.label}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
      <div className="aq-card p-6 max-w-3xl">
        <h2 className="font-bold text-base mb-3">Recent Login History</h2>
        <div className="space-y-2 text-xs">
          {history.map((h) => (
            <div key={h.id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 dark:bg-navy-800/60">
              <span>{h.email} • IP: {h.ip_address}</span>
              <span className="flex items-center gap-2"><StatusBadge status={h.status} /> {formatDateTime(h.created_at)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
