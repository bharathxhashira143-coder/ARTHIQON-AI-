import React, { useState } from 'react';
import { Bot, CheckCircle2, Lock, Mail, MapPin, Phone, ShieldCheck, Sparkles, Workflow } from 'lucide-react';
import { useToast } from '../../components/ToastContext';

const SectionShell: React.FC<{ badge: string; title: string; subtitle: string; children: React.ReactNode }> = ({
  badge,
  title,
  subtitle,
  children,
}) => (
  <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-16 aq-page-enter">
    <div className="max-w-3xl mb-12">
      <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 text-xs font-bold uppercase tracking-wider">
        {badge}
      </div>
      <h1 className="text-4xl font-extrabold text-navy-900 dark:text-white tracking-tight mt-4">{title}</h1>
      <p className="text-base text-slate-600 dark:text-slate-300 mt-3 leading-relaxed">{subtitle}</p>
    </div>
    {children}
  </div>
);

export const AboutPage: React.FC = () => (
  <SectionShell
    badge="About ARTHIQON AI"
    title="Intelligent Financial Operations for Modern Tax Practices"
    subtitle="ARTHIQON AI is engineered to help Indian Chartered Accountant firms, tax teams, and customers collaborate inside a single auditable platform."
  >
    <div className="grid md:grid-cols-2 gap-6">
      <div className="aq-card p-6">
        <h3 className="text-lg font-bold text-navy-900 dark:text-white">Our Mission</h3>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-2 leading-relaxed">
          Eliminate repetitive manual document chasing and transaction classification while keeping qualified
          human professionals firmly in command of every tax computation, review, and statutory decision.
        </p>
      </div>
      <div className="aq-card p-6">
        <h3 className="text-lg font-bold text-navy-900 dark:text-white">Design Principles</h3>
        <ul className="space-y-2 mt-3 text-sm text-slate-600 dark:text-slate-300">
          <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> AI assists professionals — never fabricates or auto-files.</li>
          <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Every extracted value retains its page reference & confidence.</li>
          <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Backend-enforced RBAC with immutable audit records.</li>
        </ul>
      </div>
    </div>
  </SectionShell>
);

export const PlatformPage: React.FC = () => (
  <SectionShell
    badge="Platform Architecture"
    title="Six Portals. One Connected Database."
    subtitle="From client document uploads to Super Admin governance, every action flows across a unified REST API and SQLAlchemy data model."
  >
    <div className="grid md:grid-cols-3 gap-5">
      {[
        ['Customer Portal', 'Masked PAN profile, case tracking, multi-file upload, AI support, notifications, and fee invoices.'],
        ['Support Desk', 'Unified query queue, AI intent classification, customer matching, and email intelligence drafts.'],
        ['Accountant Workspace', 'Assigned cases, extraction verification, bank statement analysis, draft workpapers, checklists.'],
        ['CA Review & Approval', 'Dedicated review queue, inconsistency checks, comments, approve/reject/return controls.'],
        ['Admin Control Centre', 'Real-time KPIs, users, employees, AI agent management, finance, reports, CSV/Excel exports, audit logs.'],
        ['Super Admin Console', 'Multi-organisation management, system health, security posture, and global configuration.'],
      ].map(([title, desc]) => (
        <div key={title} className="aq-card p-6">
          <Workflow className="h-5 w-5 text-blue-600 mb-3" />
          <h3 className="font-bold text-navy-900 dark:text-white">{title}</h3>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-2">{desc}</p>
        </div>
      ))}
    </div>
  </SectionShell>
);

export const FeaturesPage: React.FC = () => (
  <SectionShell
    badge="Features"
    title="Everything Needed to Run an AI-Assisted Tax Practice"
    subtitle="Built with real backend execution paths, document parsing, financial analytics, and role-level security."
  >
    <div className="grid md:grid-cols-2 gap-5">
      {[
        ['Document Intelligence Engine', 'Parses PDF, Excel, CSV, TXT, and JSON files with SHA-256 duplicate checks, missing-field detection, and source references.'],
        ['Bank Statement Analysis', 'Normalizes credits/debits, categorizes salary, interest, rent, dividend, refund, investment, and flags unusual transfers.'],
        ['Historical AY Comparison', 'Compares assessment years side-by-side to highlight material changes in income sources and deductions.'],
        ['Tax Workpaper Assistant', 'Generates draft Old vs New regime estimates with explicit disclaimers pending CA verification.'],
        ['Exports & Reporting', 'One-click CSV and Excel (.xlsx) exports for cases, customers, revenue, employees, transactions, and AI executions.'],
        ['Local Ollama Integration', 'Live connectivity checks against Ollama or OpenAI-compatible APIs with transparent deterministic fallback when offline.'],
      ].map(([title, desc]) => (
        <div key={title} className="aq-card p-6">
          <Sparkles className="h-5 w-5 text-violet-600 mb-2.5" />
          <h3 className="font-bold text-navy-900 dark:text-white">{title}</h3>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-2">{desc}</p>
        </div>
      ))}
    </div>
  </SectionShell>
);

export const AIAgentsPublicPage: React.FC = () => (
  <SectionShell
    badge="Multi-Agent AI"
    title="8 Specialised Agents Coordinated by a Central Orchestrator"
    subtitle="Each agent has scoped permissions, tool registries, execution logs, latency tracking, retry controls, and human-review escalation."
  >
    <div className="grid md:grid-cols-2 gap-5">
      {[
        ['CIA-01 · Customer Intelligence Agent', 'Classifies customer queries, answers workflow FAQs, and escalates tax notice or urgent disputes.'],
        ['EIA-02 · Email Intelligence Agent', 'Categorizes incoming emails, matches customers/cases, drafts replies, and suggests new cases.'],
        ['DIA-03 · Document Intelligence Agent', 'Identifies doc types (Form 16, AIS, 26AS, Bank Statement), extracts structured values, detects duplicates.'],
        ['FAA-04 · Financial Analysis Agent', 'Imports bank rows, categorizes cashflows, flags high-value unusual credits, unmatched and duplicate postings.'],
        ['HCA-05 · Historical Comparison Agent', 'Tracks year-over-year changes across income heads and deductions without labeling variance as error.'],
        ['CMA-06 · Case Management Agent', 'Suggests priority levels, recommends lowest-workload accountants, and flags approaching/overdue deadlines.'],
        ['TWA-07 · Tax Workpaper Assistant', 'Builds versioned draft computation workpapers and highlights missing mandatory documents.'],
        ['NFA-08 · Notification Agent', 'Creates missing-doc reminders, assignment alerts, and CA approval updates with honest delivery tracking.'],
      ].map(([title, desc]) => (
        <div key={title} className="aq-card p-6 flex gap-4">
          <div className="h-10 w-10 rounded-xl bg-violet-50 dark:bg-violet-950/60 text-violet-600 dark:text-violet-400 flex items-center justify-center shrink-0">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <h3 className="font-bold text-navy-900 dark:text-white">{title}</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">{desc}</p>
          </div>
        </div>
      ))}
    </div>
  </SectionShell>
);

export const ServicesPage: React.FC = () => (
  <SectionShell
    badge="Services"
    title="Income Tax & Advisory Workflows"
    subtitle="Professional service fees are tracked transparently and kept strictly separate from government tax challan payments."
  >
    <div className="grid md:grid-cols-3 gap-5">
      {[
        ['ITR-1 Filing', '₹2,499', 'Salaried individuals, savings/FD interest, and standard deduction reconciliation.'],
        ['ITR-2 Capital Gains', '₹4,999', 'Equity, mutual funds, property capital gains, and dividend TDS matching.'],
        ['ITR-3 Business', '₹8,999', 'Proprietorships, P&L reconciliation, current account bank analysis.'],
        ['ITR-4 Presumptive', '₹3,499', 'Professionals and small businesses under Sections 44AD / 44ADA.'],
        ['TDS Reconciliation', '₹2,999', 'Form 16, AIS, and Form 26AS mismatch review and documentation.'],
        ['Tax Notice Response', '₹5,999', 'Human CA review and structured response preparation for notices.'],
      ].map(([title, price, desc]) => (
        <div key={title} className="aq-card p-6">
          <div className="text-xs font-bold uppercase tracking-wider text-blue-600">Professional Fee</div>
          <h3 className="text-lg font-bold text-navy-900 dark:text-white mt-1">{title}</h3>
          <div className="text-2xl font-extrabold text-navy-900 dark:text-white mt-2">{price} <span className="text-xs font-normal text-slate-400">+ GST</span></div>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-3">{desc}</p>
        </div>
      ))}
    </div>
  </SectionShell>
);

export const SecurityPage: React.FC = () => (
  <SectionShell
    badge="Security & Privacy"
    title="Enterprise Controls for Confidential Financial Data"
    subtitle="Designed from the ground up to protect personal taxpayer records, documents, and professional approvals."
  >
    <div className="grid md:grid-cols-2 gap-5">
      {[
        ['PBKDF2 Password Hashing', 'Passwords hashed with per-user salts using 200,000 iterations of PBKDF2-HMAC-SHA256.'],
        ['Server-Side RBAC', 'Every REST endpoint verifies JWT authenticity and role-specific permissions on the backend.'],
        ['Private Document Isolation', 'Customers can strictly access only their own uploaded files; cross-account access returns HTTP 403.'],
        ['PAN Masking', 'PAN values are masked across UI lists, summaries, and exports to minimize unnecessary exposure.'],
        ['Immutable Audit Trail', 'No edit or delete endpoints exist for audit records; sensitive actions are recorded automatically.'],
        ['Zero Government Credentials', 'ARTHIQON AI never requests or stores government e-filing portal passwords or OTPs.'],
      ].map(([title, desc]) => (
        <div key={title} className="aq-card p-6 flex gap-4">
          <div className="h-10 w-10 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600 flex items-center justify-center shrink-0">
            <Lock className="h-5 w-5" />
          </div>
          <div>
            <h3 className="font-bold text-navy-900 dark:text-white">{title}</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">{desc}</p>
          </div>
        </div>
      ))}
    </div>
  </SectionShell>
);

export const ContactPage: React.FC = () => {
  const { toast } = useToast();
  const [form, setForm] = useState({ name: '', email: '', firm: '', message: '' });

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    toast('Thank you! Your enquiry has been captured locally (demo mode).', 'success');
    setForm({ name: '', email: '', firm: '', message: '' });
  };

  return (
    <SectionShell
      badge="Contact"
      title="Connect with ARTHIQON AI"
      subtitle="Questions about enterprise deployments, Ollama setup, or multi-branch CA firm onboarding?"
    >
      <div className="grid md:grid-cols-12 gap-8">
        <div className="md:col-span-5 space-y-4">
          <div className="aq-card p-6 space-y-4">
            <div className="flex items-start gap-3">
              <Mail className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <div className="text-sm font-bold">Email</div>
                <div className="text-sm text-slate-500">ops@arthiqon.ai</div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <Phone className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <div className="text-sm font-bold">Phone</div>
                <div className="text-sm text-slate-500">+91-80-4120-8800</div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <MapPin className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <div className="text-sm font-bold">Headquarters</div>
                <div className="text-sm text-slate-500">Indiranagar, Bengaluru, Karnataka</div>
              </div>
            </div>
          </div>
          <div className="aq-card p-5 bg-blue-50/60 dark:bg-blue-950/30 border-blue-200/70 dark:border-blue-900">
            <div className="flex items-center gap-2 text-sm font-bold text-blue-800 dark:text-blue-300">
              <ShieldCheck className="h-4 w-4" /> Transparent Demo Mode
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1.5">
              Sign in with the seeded role accounts on the Login page to inspect live API workflows.
            </p>
          </div>
        </div>
        <form onSubmit={submit} className="md:col-span-7 aq-card p-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="aq-label">Full Name</label>
              <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="aq-input" placeholder="Your name" />
            </div>
            <div>
              <label className="aq-label">Work Email</label>
              <input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="aq-input" placeholder="name@firm.in" />
            </div>
          </div>
          <div>
            <label className="aq-label">Firm / Organisation</label>
            <input value={form.firm} onChange={(e) => setForm({ ...form, firm: e.target.value })} className="aq-input" placeholder="CA Firm or Business Name" />
          </div>
          <div>
            <label className="aq-label">Message</label>
            <textarea required rows={4} value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} className="aq-input" placeholder="Tell us about your practice workflow needs..." />
          </div>
          <button type="submit" className="aq-btn-primary">Send Enquiry</button>
        </form>
      </div>
    </SectionShell>
  );
};
