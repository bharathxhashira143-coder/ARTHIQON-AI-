import React, { useEffect, useState } from 'react';
import { Activity, Building2, Database, HardDrive, Plus, ShieldCheck, Users } from 'lucide-react';
import { apiFetch } from '../../api/client';
import { useToast } from '../../components/ToastContext';
import { formatDateTime, Modal, PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/UI';

export const SuperAdminDashboardPage: React.FC = () => {
  const { toast } = useToast();
  const [data, setData] = useState<any>(null);
  const [backups, setBackups] = useState<any[]>([]);
  const [backingUp, setBackingUp] = useState(false);

  const load = () => {
    apiFetch('/api/super-admin/dashboard').then(setData);
    apiFetch('/api/super-admin/backups').then((res) => setBackups(res.backups || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const createBackup = async () => {
    setBackingUp(true);
    try {
      const res = await apiFetch('/api/super-admin/backup', { method: 'POST' });
      toast(`Backup created: ${res.filename} (${res.size_kb} KB)`, 'success');
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    } finally {
      setBackingUp(false);
    }
  };

  if (!data) return <SkeletonGrid count={4} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Super Admin Global Console"
        subtitle="Organisation-wide governance, infrastructure health, backups, and security controls."
        actions={
          <button onClick={createBackup} disabled={backingUp} className="aq-btn-primary">
            <HardDrive className="h-4 w-4" />
            {backingUp ? 'Creating Snapshot…' : 'Create DB Backup'}
          </button>
        }
      />
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Organisations" value={data.stats.organisations} icon={<Building2 className="h-5 w-5" />} tone="blue" />
        <StatCard title="Total Users" value={data.stats.total_users} icon={<Users className="h-5 w-5" />} tone="violet" />
        <StatCard title="Total Cases" value={data.stats.total_cases} icon={<Database className="h-5 w-5" />} tone="emerald" />
        <StatCard title="Audit Events" value={data.stats.audit_events} icon={<ShieldCheck className="h-5 w-5" />} tone="navy" />
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 aq-card p-6 grid sm:grid-cols-2 gap-4 text-sm">
          <div><span className="text-xs text-slate-400">Application</span><div className="font-bold">{data.system.app_name} v{data.system.version}</div></div>
          <div><span className="text-xs text-slate-400">Database Engine</span><div className="font-bold">{data.system.database_engine}</div></div>
          <div><span className="text-xs text-slate-400">Database / Uploads Size</span><div className="font-bold">{data.system.database_size_kb ?? 0} KB / {data.system.uploads_size_kb ?? 0} KB</div></div>
          <div><span className="text-xs text-slate-400">Python Runtime</span><div className="font-bold">{data.system.python_version}</div></div>
          <div><span className="text-xs text-slate-400">AI Provider</span><div className="font-bold">{data.system.ai_provider.provider} ({data.system.ai_provider.online ? 'Connected' : 'Deterministic Fallback'})</div></div>
          <div><span className="text-xs text-slate-400">OTP Mode</span><div className="font-bold">{data.system.otp_simulation_mode ? 'Development Simulation' : 'Live Provider'}</div></div>
          <div><span className="text-xs text-slate-400">Payments / Email</span><div className="font-bold">{data.system.payment_mode} / {data.system.email_provider}</div></div>
          <div><span className="text-xs text-slate-400">Last Backup</span><div className="font-bold">{data.system.last_backup_at ? formatDateTime(data.system.last_backup_at) : 'No snapshots yet'}</div></div>
        </div>

        <div className="lg:col-span-5 aq-card p-6">
          <h2 className="font-bold text-base mb-3">Database Snapshots ({backups.length})</h2>
          {backups.length === 0 ? (
            <p className="text-xs text-slate-500">No snapshots created yet. Click &ldquo;Create DB Backup&rdquo; to save a timestamped local SQLite backup.</p>
          ) : (
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {backups.map((b) => (
                <div key={b.filename} className="p-3 rounded-xl bg-slate-50 dark:bg-navy-800/60 flex items-center justify-between gap-2 text-xs">
                  <div className="min-w-0">
                    <div className="font-mono font-semibold truncate">{b.filename}</div>
                    <div className="text-slate-400">{formatDateTime(b.created_at)}</div>
                  </div>
                  <span className="font-semibold text-emerald-600 shrink-0">{b.size_kb} KB</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export const SuperAdminOrgsPage: React.FC = () => {
  const { toast } = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: '', code: '', city: 'Mumbai', state: 'Maharashtra', email: '' });

  const load = () => apiFetch('/api/super-admin/organisations').then(setRows);
  useEffect(() => {
    load();
  }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/super-admin/organisations', { method: 'POST', body: JSON.stringify(form) });
      toast('Organisation created.', 'success');
      setOpen(false);
      load();
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div>
      <PageHeader title="Organisations" subtitle="Manage CA firms and practice tenants." actions={<button onClick={() => setOpen(true)} className="aq-btn-primary"><Plus className="h-4 w-4" /> Add Organisation</button>} />
      <div className="grid md:grid-cols-2 gap-5">
        {rows.map((o) => (
          <div key={o.id} className="aq-card p-6 space-y-2">
            <div className="flex justify-between items-start">
              <div><div className="font-mono text-xs aq-accent-text">{o.code}</div><h3 className="font-bold text-lg">{o.name}</h3></div>
              <StatusBadge status={o.status} />
            </div>
            <div className="text-xs text-slate-500">{o.city}, {o.state} • Plan: {o.plan} • FRN: {o.firm_registration_no || '—'}</div>
          </div>
        ))}
      </div>
      <Modal open={open} onClose={() => setOpen(false)} title="New Organisation">
        <form onSubmit={create} className="space-y-4">
          <input required placeholder="Firm Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="aq-input" />
          <input required placeholder="Code (e.g. AQ-MUM)" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} className="aq-input" />
          <input placeholder="Contact Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="aq-input" />
          <div className="grid grid-cols-2 gap-3">
            <input placeholder="City" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} className="aq-input" />
            <input placeholder="State" value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="aq-input" />
          </div>
          <button type="submit" className="aq-btn-primary w-full">Create</button>
        </form>
      </Modal>
    </div>
  );
};

export const SuperAdminSecurityPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    apiFetch('/api/super-admin/security').then(setData);
  }, []);
  if (!data) return <SkeletonGrid count={2} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Security Posture" subtitle="Active platform security, privacy, and compliance controls." />
      <div className="aq-card divide-y divide-slate-100 dark:divide-navy-800">
        {data.controls.map((c: any) => (
          <div key={c.name} className="p-4 flex items-center justify-between gap-3">
            <div>
              <div className="font-bold text-sm">{c.name}</div>
              <div className="text-xs text-slate-500">{c.value}</div>
            </div>
            <StatusBadge status={c.status} />
          </div>
        ))}
      </div>
      <div className="grid sm:grid-cols-2 gap-4">
        <StatCard title="Failed Login Events" value={data.failed_login_events} icon={<Activity className="h-5 w-5" />} tone="rose" />
        <StatCard title="Immutable Audit Records" value={data.total_audit_records} icon={<ShieldCheck className="h-5 w-5" />} tone="emerald" />
      </div>
    </div>
  );
};
