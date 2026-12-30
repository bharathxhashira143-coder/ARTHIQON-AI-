import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  Bot,
  Briefcase,
  Download,
  FileText,
  Lock,
  Mail,
  Plus,
  ShieldCheck,
  UserCheck,
  Users,
  Wallet,
} from 'lucide-react';
import { apiDownload, apiFetch } from '../../api/client';
import { useToast } from '../../components/ToastContext';
import { formatDate, formatDateTime, formatINR, Modal, PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/UI';

const CHART_COLORS = ['#2563EB', '#7C3AED', '#059669', '#D97706', '#E11D48', '#0F1B35'];

// ---------------------------------------------------------------------------
// Admin Overview Dashboard (Database-driven KPIs & Recharts)
// ---------------------------------------------------------------------------
export const AdminDashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    apiFetch('/api/admin/dashboard').then(setData);
  }, []);
  if (!data) return <SkeletonGrid count={4} />;
  const { stats, charts, recent_activities } = data;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Admin Control Centre"
        subtitle="Real-time database-driven metrics across customers, cases, employees, revenue, and AI operations."
        actions={
          <>
            <Link to="/admin/ai-monitoring" className="aq-btn-secondary"><Bot className="h-4 w-4" /> AI Command Centre</Link>
            <Link to="/admin/reports" className="aq-btn-primary"><Download className="h-4 w-4" /> Export Reports</Link>
          </>
        }
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Customers" value={stats.total_customers} subtitle={`${stats.total_users} total users`} icon={<Users className="h-5 w-5" />} tone="blue" />
        <StatCard title="Active Cases" value={stats.active_cases} subtitle={`${stats.overdue_cases} overdue • ${stats.pending_approvals} CA queue`} icon={<Briefcase className="h-5 w-5" />} tone="violet" />
        <StatCard title="Revenue Collected" value={formatINR(stats.revenue_collected)} subtitle={`Pending: ${formatINR(stats.revenue_pending)}`} icon={<Wallet className="h-5 w-5" />} tone="emerald" />
        <StatCard title="AI Executions" value={stats.ai_executions} subtitle={`${stats.documents_uploaded} docs • ${stats.ai_failed} failed`} icon={<Activity className="h-5 w-5" />} tone="navy" />
      </div>

      <div className="grid sm:grid-cols-4 gap-4">
        <StatCard title="Employees" value={stats.total_employees} subtitle={`${stats.total_accountants} accountants • ${stats.total_cas} CAs`} icon={<UserCheck className="h-5 w-5" />} tone="blue" />
        <StatCard title="Pending Doc Cases" value={stats.pending_cases} icon={<FileText className="h-5 w-5" />} tone="amber" />
        <StatCard title="Completed / Approved" value={stats.completed_cases} icon={<ShieldCheck className="h-5 w-5" />} tone="emerald" />
        <StatCard title="Pending CA Approvals" value={stats.pending_approvals} icon={<Lock className="h-5 w-5" />} tone="rose" />
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 aq-card p-6">
          <h2 className="font-bold text-base mb-4">Revenue Trend (Test Mode Invoices)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.revenue_trend}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="month" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Bar dataKey="collected" name="Collected (INR)" fill="#2563EB" radius={[6, 6, 0, 0]} />
                <Bar dataKey="pending" name="Pending (INR)" fill="#7C3AED" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-6 aq-card p-6">
          <h2 className="font-bold text-base mb-4">Case Status Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={charts.case_status} dataKey="count" nameKey="status" cx="50%" cy="50%" outerRadius={90} label>
                  {charts.case_status.map((_: any, i: number) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-6 aq-card p-6">
          <h2 className="font-bold text-base mb-4">Employee Workload</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.employee_workload} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis type="number" fontSize={12} />
                <YAxis type="category" dataKey="name" width={120} fontSize={11} />
                <Tooltip />
                <Bar dataKey="assigned" name="Assigned Cases" fill="#059669" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-6 aq-card p-6">
          <h2 className="font-bold text-base mb-4">AI Agent Performance (Executions)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.agent_performance}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="name" fontSize={11} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Bar dataKey="executions" name="Runs" fill="#7C3AED" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="aq-card p-6">
        <div className="flex justify-between items-center mb-3">
          <h2 className="font-bold text-base">Recent Audit Activity</h2>
          <Link to="/admin/audit-logs" className="text-xs font-semibold text-blue-600 hover:underline">View Immutable Log</Link>
        </div>
        <div className="space-y-2 text-xs">
          {recent_activities.map((a: any) => (
            <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 p-2.5 rounded-lg bg-slate-50 dark:bg-navy-800/60">
              <span><strong>{a.user_email}</strong> ({a.user_role}) — <span className="font-mono text-blue-600">{a.action}</span> on {a.entity_type}</span>
              <span className="text-slate-400">{formatDateTime(a.created_at)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Admin Users Management
// ---------------------------------------------------------------------------
export const AdminUsersPage: React.FC = () => {
  const { toast } = useToast();
  const [users, setUsers] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ full_name: '', email: '', phone: '', role: 'accountant', password: 'Arthiqon@2026' });

  const load = () => apiFetch(`/api/admin/users?search=${encodeURIComponent(search)}`).then(setUsers);
  useEffect(() => {
    load();
  }, [search]);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/admin/users', { method: 'POST', body: JSON.stringify(form) });
      toast('User created.', 'success');
      setOpen(false);
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const toggleStatus = async (u: any) => {
    const next = u.status === 'active' ? 'deactivated' : 'active';
    await apiFetch(`/api/admin/users/${u.id}`, { method: 'PUT', body: JSON.stringify({ status: next }) });
    toast(`Account set to ${next}.`, 'success');
    load();
  };

  return (
    <div>
      <PageHeader
        title="User Management"
        subtitle="Create accounts, assign roles, and activate or deactivate access."
        actions={
          <>
            <input value={search} onChange={(e) => setSearch(e.target.value)} className="aq-input w-56 py-2" placeholder="Search users…" />
            <button onClick={() => setOpen(true)} className="aq-btn-primary"><Plus className="h-4 w-4" /> Add User</button>
          </>
        }
      />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">User</th>
              <th className="py-3 px-4">Role</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Last Login</th>
              <th className="py-3 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="py-3 px-4"><div className="font-semibold">{u.full_name}</div><div className="text-xs text-slate-400">{u.email}</div></td>
                <td className="py-3 px-4 text-xs uppercase font-bold">{u.role}</td>
                <td className="py-3 px-4"><StatusBadge status={u.status} /></td>
                <td className="py-3 px-4 text-xs text-slate-400">{formatDateTime(u.last_login_at)}</td>
                <td className="py-3 px-4 text-right">
                  <button onClick={() => toggleStatus(u)} className="text-xs font-semibold text-blue-600 hover:underline">
                    {u.status === 'active' ? 'Deactivate' : 'Activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Create User">
        <form onSubmit={create} className="space-y-4">
          <div><label className="aq-label">Full Name</label><input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="aq-input" /></div>
          <div><label className="aq-label">Email</label><input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="aq-input" /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="aq-label">Phone</label><input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="aq-input" /></div>
            <div>
              <label className="aq-label">Role</label>
              <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="aq-input">
                <option value="customer">Customer</option>
                <option value="support">Support</option>
                <option value="accountant">Accountant</option>
                <option value="ca">CA</option>
                <option value="admin">Admin</option>
              </select>
            </div>
          </div>
          <div><label className="aq-label">Temporary Password</label><input required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="aq-input" /></div>
          <button type="submit" className="aq-btn-primary w-full">Create User</button>
        </form>
      </Modal>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Admin Employees, Customers, Cases, Documents
// ---------------------------------------------------------------------------
export const AdminEmployeesPage: React.FC = () => {
  const { toast } = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ full_name: '', email: '', role: 'accountant', department: 'Direct Tax', designation: 'Tax Accountant', icai_membership_no: '' });

  const load = () => apiFetch('/api/admin/employees').then(setRows);
  useEffect(() => {
    load();
  }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/admin/employees', { method: 'POST', body: JSON.stringify(form) });
      toast('Employee onboarded.', 'success');
      setOpen(false);
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div>
      <PageHeader title="Employee Management" subtitle="Manage accountants, CAs, support executives, and workload capacity." actions={<button onClick={() => setOpen(true)} className="aq-btn-primary"><Plus className="h-4 w-4" /> Add Employee</button>} />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Code</th><th className="py-3 px-4">Name</th><th className="py-3 px-4">Department</th><th className="py-3 px-4">Role</th><th className="py-3 px-4">Workload</th><th className="py-3 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {rows.map((e) => (
              <tr key={e.id}>
                <td className="py-3 px-4 font-mono text-xs">{e.employee_code}</td>
                <td className="py-3 px-4"><div className="font-semibold">{e.full_name}</div><div className="text-xs text-slate-400">{e.email}</div></td>
                <td className="py-3 px-4 text-xs">{e.department} • {e.designation}</td>
                <td className="py-3 px-4 text-xs uppercase font-bold">{e.role}</td>
                <td className="py-3 px-4 text-xs">{e.active_cases} / {e.max_capacity} active ({e.completed_cases} done)</td>
                <td className="py-3 px-4"><StatusBadge status={e.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal open={open} onClose={() => setOpen(false)} title="Add Employee">
        <form onSubmit={create} className="space-y-4">
          <input required placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="aq-input" />
          <input required type="email" placeholder="Work Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="aq-input" />
          <div className="grid grid-cols-2 gap-3">
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="aq-input"><option value="accountant">Accountant</option><option value="ca">CA</option><option value="support">Support</option></select>
            <input placeholder="Department" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} className="aq-input" />
          </div>
          <input placeholder="Designation" value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} className="aq-input" />
          <input placeholder="ICAI Membership No. (if CA)" value={form.icai_membership_no} onChange={(e) => setForm({ ...form, icai_membership_no: e.target.value })} className="aq-input" />
          <button type="submit" className="aq-btn-primary w-full">Save Employee</button>
        </form>
      </Modal>
    </div>
  );
};

export const AdminCustomersPage: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => {
    apiFetch('/api/admin/customers').then(setRows);
  }, []);
  return (
    <div>
      <PageHeader title="Customer Management" subtitle="All registered customers with masked PAN, case counts, and fee totals." />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Code</th><th className="py-3 px-4">Customer</th><th className="py-3 px-4">Masked PAN</th><th className="py-3 px-4">Cases</th><th className="py-3 px-4">Docs</th><th className="py-3 px-4">Total Paid</th><th className="py-3 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {rows.map((c) => (
              <tr key={c.id}>
                <td className="py-3 px-4 font-mono text-xs">{c.customer_code}</td>
                <td className="py-3 px-4"><div className="font-semibold">{c.full_name}</div><div className="text-xs text-slate-400">{c.email}</div></td>
                <td className="py-3 px-4 font-mono text-xs">{c.pan_masked}</td>
                <td className="py-3 px-4 text-xs">{c.cases_count}</td>
                <td className="py-3 px-4 text-xs">{c.documents_count}</td>
                <td className="py-3 px-4 text-xs font-semibold">{formatINR(c.total_paid)}</td>
                <td className="py-3 px-4"><StatusBadge status={c.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const AdminCasesPage: React.FC = () => {
  const { toast } = useToast();
  const [cases, setCases] = useState<any[]>([]);
  const [emps, setEmps] = useState<any[]>([]);
  const load = () => {
    apiFetch('/api/cases').then(setCases);
    apiFetch('/api/admin/employees').then(setEmps).catch(() => {});
  };
  useEffect(() => {
    load();
  }, []);

  const assign = async (caseId: number, empId: string) => {
    await apiFetch(`/api/cases/${caseId}`, { method: 'PUT', body: JSON.stringify({ assigned_accountant_id: Number(empId) }) });
    toast('Accountant assigned.', 'success');
    load();
  };

  return (
    <div>
      <PageHeader title="Case Management" subtitle="Assign accountants, monitor deadlines, and open any case workspace." />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Case</th><th className="py-3 px-4">Customer</th><th className="py-3 px-4">Priority</th><th className="py-3 px-4">Status</th><th className="py-3 px-4">Assigned Accountant</th><th className="py-3 px-4">Due</th><th className="py-3 px-4 text-right">Open</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {cases.map((c) => (
              <tr key={c.id}>
                <td className="py-3 px-4 font-mono text-xs font-bold">{c.case_number}</td>
                <td className="py-3 px-4"><div className="font-semibold">{c.customer_name}</div><div className="text-xs text-slate-400">{c.service_type}</div></td>
                <td className="py-3 px-4"><StatusBadge status={c.priority} /></td>
                <td className="py-3 px-4"><StatusBadge status={c.status} /></td>
                <td className="py-3 px-4">
                  <select value={c.assigned_accountant_id || ''} onChange={(e) => assign(c.id, e.target.value)} className="rounded-lg border border-slate-200 dark:border-navy-700 bg-white dark:bg-navy-800 px-2 py-1 text-xs">
                    <option value="">Unassigned</option>
                    {emps.filter((e) => e.role === 'accountant').map((e) => (
                      <option key={e.id} value={e.id}>{e.full_name}</option>
                    ))}
                  </select>
                </td>
                <td className={`py-3 px-4 text-xs ${c.is_overdue ? 'text-rose-600 font-bold' : ''}`}>{formatDate(c.due_date)}</td>
                <td className="py-3 px-4 text-right"><Link to={`/accountant/workspace/${c.id}`} className="text-xs font-semibold text-blue-600 hover:underline">Workspace</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const AdminDocumentsPage: React.FC = () => {
  const { toast } = useToast();
  const [docs, setDocs] = useState<any[]>([]);
  const load = () => apiFetch('/api/documents').then(setDocs);
  useEffect(() => {
    load();
  }, []);

  const reprocess = async (id: number) => {
    await apiFetch(`/api/documents/${id}/process`, { method: 'POST' });
    toast('Reprocessed with Document Intelligence Agent.', 'success');
    load();
  };

  return (
    <div>
      <PageHeader title="Document Management" subtitle="Monitor extraction status, duplicates, and processing across all customer accounts." />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Filename</th><th className="py-3 px-4">Customer</th><th className="py-3 px-4">Category</th><th className="py-3 px-4">Status</th><th className="py-3 px-4">Confidence</th><th className="py-3 px-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {docs.map((d) => (
              <tr key={d.id}>
                <td className="py-3 px-4 font-semibold text-xs">{d.original_filename} {d.is_duplicate && <StatusBadge status="pending" />}</td>
                <td className="py-3 px-4 text-xs">{d.customer_name}</td>
                <td className="py-3 px-4 text-xs">{d.category}</td>
                <td className="py-3 px-4"><StatusBadge status={d.status} /></td>
                <td className="py-3 px-4 text-xs">{d.extraction ? `${Math.round(d.extraction.confidence * 100)}%` : '—'}</td>
                <td className="py-3 px-4 text-right"><button onClick={() => reprocess(d.id)} className="text-xs font-semibold text-blue-600 hover:underline">Reprocess</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Finance, Notifications/Emails, Reports, Audit, Roles, Settings
// ---------------------------------------------------------------------------
export const AdminFinancePage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    apiFetch('/api/admin/finance').then(setData);
  }, []);
  if (!data) return <SkeletonGrid count={3} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Finance & Payments" subtitle="Professional service fee billing & test-mode payment ledger." />
      <div className="grid sm:grid-cols-3 gap-4">
        <StatCard title="Collected Revenue" value={formatINR(data.summary.collected_revenue)} icon={<Wallet className="h-5 w-5" />} tone="emerald" />
        <StatCard title="Pending Invoices" value={formatINR(data.summary.pending_invoices)} icon={<FileText className="h-5 w-5" />} tone="amber" />
        <StatCard title="Overdue Invoices" value={formatINR(data.summary.overdue_invoices)} icon={<Activity className="h-5 w-5" />} tone="rose" />
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="aq-card p-6">
          <h2 className="font-bold text-base mb-3">Invoices</h2>
          <div className="space-y-2.5 text-xs">
            {data.invoices.map((i: any) => (
              <div key={i.id} className="p-3 rounded-xl bg-slate-50 dark:bg-navy-800/60 flex justify-between items-center">
                <div><div className="font-mono font-bold">{i.invoice_number}</div><div>{i.customer_name} • {i.description}</div></div>
                <div className="text-right"><div className="font-bold">{formatINR(i.total_amount)}</div><StatusBadge status={i.status} /></div>
              </div>
            ))}
          </div>
        </div>
        <div className="aq-card p-6">
          <h2 className="font-bold text-base mb-3">Payment Receipts (Test Mode)</h2>
          <div className="space-y-2.5 text-xs">
            {data.payments.map((p: any) => (
              <div key={p.id} className="p-3 rounded-xl bg-slate-50 dark:bg-navy-800/60 flex justify-between items-center">
                <div><div className="font-mono font-bold">{p.receipt_number}</div><div>{p.customer_name} • {p.method}</div></div>
                <div className="text-right"><div className="font-bold text-emerald-600">{formatINR(p.amount)}</div><StatusBadge status={p.status} /></div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export const AdminNotificationsEmailsPage: React.FC = () => {
  const { toast } = useToast();
  const [notifData, setNotifData] = useState<any>(null);
  const [emails, setEmails] = useState<any[]>([]);
  const [form, setForm] = useState({ sender: 'customer@arthiqon.ai', subject: '', body: '' });

  const load = () => {
    apiFetch('/api/admin/notifications').then(setNotifData);
    apiFetch('/api/admin/emails').then(setEmails);
  };
  useEffect(() => {
    load();
  }, []);

  const simulateInbound = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch('/api/admin/emails/inbound-demo', { method: 'POST', body: JSON.stringify(form) });
    toast(`Email classified as '${res.classification}' by Email Intelligence Agent.`, 'success');
    setForm({ sender: 'customer@arthiqon.ai', subject: '', body: '' });
    load();
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Notifications & Email Intelligence" subtitle="Gmail API / Microsoft Graph integration architecture running in transparent Demo Mode." />
      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={simulateInbound} className="lg:col-span-5 aq-card p-6 space-y-3 h-fit">
          <div className="flex items-center gap-2 text-sm font-bold text-blue-600"><Mail className="h-4 w-4" /> Test Email Intelligence Agent</div>
          <input required value={form.sender} onChange={(e) => setForm({ ...form, sender: e.target.value })} className="aq-input" placeholder="Sender email" />
          <input required value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="aq-input" placeholder="Subject (e.g. Attached Form 16)" />
          <textarea required rows={3} value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} className="aq-input" placeholder="Email body…" />
          <button type="submit" className="aq-btn-primary w-full">Simulate Inbound & Classify</button>
        </form>
        <div className="lg:col-span-7 space-y-3">
          {emails.map((m) => (
            <div key={m.id} className="aq-card p-4 space-y-2">
              <div className="flex justify-between items-start gap-2">
                <div><div className="text-xs text-slate-400">From: {m.sender} → {m.recipient}</div><div className="font-bold text-sm">{m.subject}</div></div>
                <StatusBadge status={m.classification} />
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-300">{m.body}</p>
              {m.suggested_draft && (
                <div className="p-2.5 rounded-lg bg-blue-50/60 dark:bg-blue-950/30 text-[11px] whitespace-pre-line">
                  <strong>Suggested Draft:</strong> {m.suggested_draft}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {notifData && (
        <div className="aq-card p-6">
          <h2 className="font-bold text-base mb-3">Notification Templates</h2>
          <div className="grid md:grid-cols-3 gap-4">
            {notifData.templates.map((t: any) => (
              <div key={t.id} className="p-4 rounded-xl bg-slate-50 dark:bg-navy-800/60 text-xs space-y-1.5">
                <div className="font-bold text-sm">{t.name}</div>
                <div className="text-slate-400 uppercase">{t.channel}</div>
                <p className="text-slate-600 dark:text-slate-300">{t.body}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export const AdminReportsPage: React.FC = () => (
  <div>
    <PageHeader title="Reports & Analytics Exports" subtitle="Download real database reports in CSV or formatted Excel (.xlsx)." />
    <div className="grid md:grid-cols-3 gap-5">
      {[
        ['cases', 'Tax Cases Report', 'All active, pending, overdue, and approved cases.'],
        ['customers', 'Customers Report', 'Customer directory with masked PAN values.'],
        ['employees', 'Employees Report', 'Accountants, CAs, departments, and status.'],
        ['revenue', 'Revenue & Invoices', 'Service fee invoices, GST breakdown, and statuses.'],
        ['ai', 'AI Performance Report', 'All agent execution logs, modes, and latencies.'],
      ].map(([key, title, desc]) => (
        <div key={key} className="aq-card p-6 space-y-4">
          <div>
            <h3 className="font-bold text-base">{title}</h3>
            <p className="text-xs text-slate-500 mt-1">{desc}</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => apiDownload(`/api/admin/reports/export/${key}?fmt=csv`, `arthiqon_${key}.csv`)} className="aq-btn-secondary py-1.5 px-3 text-xs"><Download className="h-3.5 w-3.5" /> CSV</button>
            <button onClick={() => apiDownload(`/api/admin/reports/export/${key}?fmt=xlsx`, `arthiqon_${key}.xlsx`)} className="aq-btn-primary py-1.5 px-3 text-xs"><Download className="h-3.5 w-3.5" /> Excel</button>
          </div>
        </div>
      ))}
    </div>
  </div>
);

export const AdminAuditLogsPage: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  const [action, setAction] = useState('');
  useEffect(() => {
    apiFetch(`/api/admin/audit-logs?action=${encodeURIComponent(action)}`).then(setRows);
  }, [action]);

  return (
    <div>
      <PageHeader
        title="Immutable Audit Logs"
        subtitle="Read-only tamper-evident activity stream. Administrators cannot edit or delete audit history."
        actions={<input value={action} onChange={(e) => setAction(e.target.value)} className="aq-input w-56 py-2" placeholder="Filter by action…" />}
      />
      <div className="aq-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-navy-700 text-left text-xs uppercase text-slate-500">
              <th className="py-3 px-4">Timestamp</th><th className="py-3 px-4">Actor</th><th className="py-3 px-4">Action</th><th className="py-3 px-4">Entity</th><th className="py-3 px-4">IP</th><th className="py-3 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
            {rows.map((r) => (
              <tr key={r.id}>
                <td className="py-2.5 px-4 text-xs text-slate-400 whitespace-nowrap">{formatDateTime(r.created_at)}</td>
                <td className="py-2.5 px-4 text-xs"><strong>{r.user_email}</strong> ({r.user_role})</td>
                <td className="py-2.5 px-4 font-mono text-xs text-blue-600">{r.action}</td>
                <td className="py-2.5 px-4 text-xs">{r.entity_type} {r.entity_id ? `#${r.entity_id}` : ''}</td>
                <td className="py-2.5 px-4 font-mono text-xs">{r.ip_address}</td>
                <td className="py-2.5 px-4"><StatusBadge status={r.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const AdminRolesPage: React.FC = () => {
  const [roles, setRoles] = useState<any[]>([]);
  useEffect(() => {
    apiFetch('/api/admin/roles').then(setRoles);
  }, []);
  return (
    <div>
      <PageHeader title="Role Policies & RBAC Matrix" subtitle="Backend-enforced permissions for all 6 platform roles." />
      <div className="grid md:grid-cols-2 gap-5">
        {roles.map((r) => (
          <div key={r.role} className="aq-card p-6 space-y-3">
            <div>
              <div className="text-xs font-mono uppercase text-blue-600">{r.role}</div>
              <h3 className="font-bold text-lg">{r.label}</h3>
              <p className="text-xs text-slate-500 mt-1">{r.description}</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {r.permissions.map((p: string) => (
                <span key={p} className="px-2 py-0.5 rounded bg-slate-100 dark:bg-navy-800 font-mono text-[10px]">{p}</span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const AdminSettingsPage: React.FC = () => {
  const { toast } = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [edits, setEdits] = useState<Record<string, string>>({});

  useEffect(() => {
    apiFetch('/api/admin/settings').then((data) => {
      setRows(data);
      const init: Record<string, string> = {};
      data.forEach((s: any) => {
        init[s.key] = typeof s.value === 'string' ? s.value : JSON.stringify(s.value);
      });
      setEdits(init);
    });
  }, []);

  const save = async () => {
    const payload: Record<string, any> = {};
    for (const [k, v] of Object.entries(edits)) {
      try {
        payload[k] = JSON.parse(v);
      } catch {
        payload[k] = v;
      }
    }
    await apiFetch('/api/admin/settings', { method: 'PUT', body: JSON.stringify({ settings: payload }) });
    toast('System settings saved.', 'success');
  };

  return (
    <div>
      <PageHeader title="System Settings" subtitle="Organisation branding, assessment year, AI provider, upload limits, and security configuration." actions={<button onClick={save} className="aq-btn-primary">Save Settings</button>} />
      <div className="aq-card p-6 space-y-4">
        {rows.map((s) => (
          <div key={s.key} className="grid sm:grid-cols-12 gap-3 items-center py-2 border-b border-slate-100 dark:border-navy-800 last:border-0">
            <div className="sm:col-span-5">
              <div className="text-xs font-bold font-mono">{s.key}</div>
              <div className="text-[11px] text-slate-400">{s.category} • {s.description}</div>
            </div>
            <div className="sm:col-span-7">
              <input value={edits[s.key] ?? ''} onChange={(e) => setEdits({ ...edits, [s.key]: e.target.value })} className="aq-input py-2 text-xs font-mono" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
