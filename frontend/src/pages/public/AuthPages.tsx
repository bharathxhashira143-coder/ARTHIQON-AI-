import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, KeyRound, ShieldCheck } from 'lucide-react';
import { BrandLogo } from '../../components/BrandLogo';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../components/ToastContext';
import { apiFetch } from '../../api/client';
import { ROLE_HOME } from '../../types';

const DEMO_ACCOUNTS = [
  { role: 'Customer', email: 'customer@arthiqon.ai' },
  { role: 'Support', email: 'support@arthiqon.ai' },
  { role: 'Accountant', email: 'accountant@arthiqon.ai' },
  { role: 'CA Partner', email: 'ca@arthiqon.ai' },
  { role: 'Ops Manager', email: 'ops@arthiqon.ai' },
  { role: 'Admin', email: 'admin@arthiqon.ai' },
  { role: 'Auditor', email: 'auditor@arthiqon.ai' },
  { role: 'Super Admin', email: 'superadmin@arthiqon.ai' },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState('admin@arthiqon.ai');
  const [password, setPassword] = useState('Arthiqon@2026');
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const user = await login(email, password);
      toast(`Welcome back, ${user.full_name}`, 'success');
      navigate(ROLE_HOME[user.role]);
    } catch (err: any) {
      toast(err.message || 'Sign in failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-[calc(100vh-4rem)] flex items-center justify-center py-12 px-4 aq-page-enter">
      <div className="w-full max-w-4xl grid md:grid-cols-12 aq-card overflow-hidden shadow-elevated">
        <div className="md:col-span-5 bg-gradient-to-br from-navy-900 via-navy-800 to-blue-900 text-white p-8 flex flex-col justify-between">
          <div>
            <BrandLogo size="sm" />
            <h2 className="text-2xl font-extrabold mt-8 tracking-tight">Enterprise Access Portal</h2>
            <p className="text-sm text-blue-100/80 mt-2 leading-relaxed">
              Sign in with your role credentials. Backend RBAC enforces strict isolation across all eight workspaces.
            </p>
          </div>
          <div className="mt-8">
            <div className="text-[11px] font-bold uppercase tracking-wider text-blue-300 mb-2">
              Development Demo Accounts (Password: Arthiqon@2026)
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword('Arthiqon@2026');
                  }}
                  className="text-left px-2.5 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs transition"
                >
                  <div className="font-bold text-white">{acc.role}</div>
                  <div className="text-[10px] text-blue-200 truncate">{acc.email}</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="md:col-span-7 p-8 sm:p-10 space-y-5 bg-white dark:bg-navy-900">
          <div>
            <h1 className="text-2xl font-extrabold text-navy-900 dark:text-white">Sign in to ARTHIQON AI</h1>
            <p className="text-sm text-slate-500 mt-1">Think Smarter. Process Faster. Operate Better.</p>
          </div>
          <div>
            <label className="aq-label">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="aq-input"
              placeholder="name@arthiqon.ai"
            />
          </div>
          <div>
            <div className="flex justify-between items-center mb-1.5">
              <label className="text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                Password
              </label>
              <Link to="/forgot-password" className="text-xs font-semibold text-blue-600 hover:underline">
                Forgot password?
              </Link>
            </div>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="aq-input"
              placeholder="••••••••"
            />
          </div>
          <button type="submit" disabled={busy} className="aq-btn-primary w-full py-3">
            {busy ? 'Signing in…' : 'Sign In'}
            <ArrowRight className="h-4 w-4" />
          </button>
          <p className="text-center text-sm text-slate-500">
            New customer?{' '}
            <Link to="/register" className="font-semibold text-blue-600 hover:underline">
              Create an account
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
};

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    pan_number: '',
    taxpayer_type: 'Individual - Salaried',
    password: '',
    consent_accepted: true,
  });
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const user = await register(form);
      toast('Account created! Welcome to ARTHIQON AI.', 'success');
      navigate(ROLE_HOME[user.role]);
    } catch (err: any) {
      toast(err.message || 'Registration failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-[calc(100vh-4rem)] flex items-center justify-center py-12 px-4 aq-page-enter">
      <form onSubmit={submit} className="aq-card w-full max-w-xl p-8 space-y-4 shadow-elevated">
        <div className="text-center mb-4">
          <BrandLogo size="sm" />
          <h1 className="text-2xl font-extrabold text-navy-900 dark:text-white mt-4">Create Customer Account</h1>
          <p className="text-sm text-slate-500 mt-1">Secure taxpayer workspace with masked PAN protection.</p>
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="aq-label">Full Name</label>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="aq-input" placeholder="e.g. Neha Sharma" />
          </div>
          <div>
            <label className="aq-label">Phone</label>
            <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="aq-input" placeholder="+91-98xxx-xxxxx" />
          </div>
        </div>
        <div>
          <label className="aq-label">Email Address</label>
          <input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="aq-input" placeholder="you@example.com" />
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="aq-label">PAN (Optional, Masked in UI)</label>
            <input value={form.pan_number} onChange={(e) => setForm({ ...form, pan_number: e.target.value.toUpperCase() })} className="aq-input uppercase" placeholder="ABCDE1234F" maxLength={10} />
          </div>
          <div>
            <label className="aq-label">Taxpayer Type</label>
            <select value={form.taxpayer_type} onChange={(e) => setForm({ ...form, taxpayer_type: e.target.value })} className="aq-input">
              <option>Individual - Salaried</option>
              <option>Individual - Capital Gains</option>
              <option>Business / Proprietor</option>
              <option>Senior Citizen</option>
            </select>
          </div>
        </div>
        <div>
          <label className="aq-label">Password (min 6 characters)</label>
          <input required minLength={6} type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="aq-input" placeholder="Strong password" />
        </div>
        <label className="flex items-start gap-2 text-xs text-slate-600 dark:text-slate-400">
          <input type="checkbox" checked={form.consent_accepted} onChange={(e) => setForm({ ...form, consent_accepted: e.target.checked })} className="mt-0.5 rounded" />
          <span>I consent to secure document storage and AI-assisted financial processing under ARTHIQON AI privacy guidelines. No government portal passwords or OTPs will be collected.</span>
        </label>
        <button type="submit" disabled={busy} className="aq-btn-primary w-full py-3">
          {busy ? 'Creating Account…' : 'Register'}
        </button>
        <p className="text-center text-sm text-slate-500">
          Already registered? <Link to="/login" className="font-semibold text-blue-600 hover:underline">Sign in</Link>
        </p>
      </form>
    </div>
  );
};

export const ForgotPasswordPage: React.FC = () => {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [step, setStep] = useState<'email' | 'reset'>('email');
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [devCode, setDevCode] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const sendCode = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiFetch('/api/auth/forgot-password', {
        method: 'POST',
        body: JSON.stringify({ email }),
      });
      if (res.dev_reset_code) {
        setDevCode(res.dev_reset_code);
        setCode(res.dev_reset_code);
      }
      toast(res.message, 'info');
      setStep('reset');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  const reset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/auth/reset-password', {
        method: 'POST',
        body: JSON.stringify({ email, code, new_password: newPassword }),
      });
      toast('Password updated successfully. Please sign in.', 'success');
      navigate('/login');
    } catch (err: any) {
      toast(err.message, 'error');
    }
  };

  return (
    <div className="min-h-[calc(100vh-4rem)] flex items-center justify-center py-12 px-4 aq-page-enter">
      <div className="aq-card w-full max-w-md p-8 shadow-elevated">
        <div className="h-11 w-11 rounded-xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 flex items-center justify-center mb-4">
          <KeyRound className="h-5 w-5" />
        </div>
        <h1 className="text-2xl font-extrabold text-navy-900 dark:text-white">Reset Password</h1>
        <p className="text-sm text-slate-500 mt-1">Local OTP simulation is active in development mode.</p>
        {step === 'email' ? (
          <form onSubmit={sendCode} className="space-y-4 mt-6">
            <div>
              <label className="aq-label">Registered Email</label>
              <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="aq-input" placeholder="customer@arthiqon.ai" />
            </div>
            <button type="submit" className="aq-btn-primary w-full">Generate Reset Code</button>
          </form>
        ) : (
          <form onSubmit={reset} className="space-y-4 mt-6">
            {devCode && (
              <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-xs text-amber-900 dark:text-amber-200">
                <span className="font-bold">Dev OTP Simulation Code:</span> {devCode} (no external email sent)
              </div>
            )}
            <div>
              <label className="aq-label">Reset Code</label>
              <input required value={code} onChange={(e) => setCode(e.target.value)} className="aq-input font-mono" />
            </div>
            <div>
              <label className="aq-label">New Password</label>
              <input required minLength={6} type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="aq-input" />
            </div>
            <button type="submit" className="aq-btn-primary w-full">Reset Password</button>
          </form>
        )}
        <div className="mt-5 text-center text-sm">
          <Link to="/login" className="text-blue-600 font-semibold hover:underline">Back to Sign In</Link>
        </div>
      </div>
    </div>
  );
};
