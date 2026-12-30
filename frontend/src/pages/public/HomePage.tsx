import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  ChevronDown,
  FileSearch,
  Lock,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Users,
  Workflow,
} from 'lucide-react';

const AGENTS = [
  { code: 'CIA-01', name: 'Customer Intelligence', desc: 'Intent detection, entity extraction, and routing.' },
  { code: 'EIA-02', name: 'Email Intelligence', desc: 'Classifies emails, matches cases, drafts replies.' },
  { code: 'DIA-03', name: 'Document Intelligence', desc: 'Extracts Form 16, AIS, 26AS & bank fields with page refs.' },
  { code: 'FAA-04', name: 'Financial Analysis', desc: 'Normalizes bank transactions, flags anomalies & duplicates.' },
  { code: 'HCA-05', name: 'Historical Comparison', desc: 'Compares assessment years for income & investment deltas.' },
  { code: 'CMA-06', name: 'Case Management', desc: 'Priority scoring, workload balance, deadline escalation.' },
  { code: 'TWA-07', name: 'Tax Workpaper Assistant', desc: 'Drafts Old vs New regime computations & missing lists.' },
  { code: 'NFA-08', name: 'Notification Agent', desc: 'Generates document reminders & CA approval alerts.' },
];

const FAQS = [
  {
    q: 'Can ARTHIQON AI approve or independently file income tax returns?',
    a: 'No. By design, AI strictly assists with extraction, categorization, and draft workpapers. Only an authorised Chartered Accountant (CA) can approve a case after human review. ARTHIQON AI never collects government portal passwords or OTPs.',
  },
  {
    q: 'What happens if local Ollama is not running?',
    a: 'ARTHIQON AI checks live provider connectivity honestly. When Ollama is offline or an external LLM key is not configured, the platform displays its fallback status clearly and runs verified deterministic document extraction and financial analysis workflows without fabricating model output.',
  },
  {
    q: 'How are customer documents secured and isolated?',
    a: 'Private uploads are stored outside public web directories in per-customer folders with extension allowlists, size limits, and SHA-256 duplicate checks. Previews and downloads require authenticated backend requests that enforce ownership and role permissions.',
  },
  {
    q: 'Are third-party integrations like Gmail, SMS, and payments live by default?',
    a: 'External services remain clearly marked in Demo/Test mode until real credentials are configured in the environment. Professional service fee invoices are strictly separated from government tax challan payments.',
  },
];

export const HomePage: React.FC = () => {
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="aq-page-enter">
      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-b from-white via-blue-50/40 to-slate-50 dark:from-navy-950 dark:via-navy-900 dark:to-navy-950 border-b border-slate-200/70 dark:border-navy-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 lg:py-28 grid lg:grid-cols-12 gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
            className="lg:col-span-7"
          >
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-blue-50 dark:bg-blue-950/60 border border-blue-200/70 dark:border-blue-800/60 text-xs font-semibold text-blue-700 dark:text-blue-300 mb-6">
              <Sparkles className="h-3.5 w-3.5" />
              Enterprise Multi-Agent Financial Operations Platform
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-navy-900 dark:text-white leading-[1.08]">
              Think Smarter. <br />
              <span className="bg-gradient-to-r from-blue-600 to-violet-600 bg-clip-text text-transparent">
                Process Faster.
              </span>{' '}
              Operate Better.
            </h1>
            <p className="text-lg text-slate-600 dark:text-slate-300 mt-6 max-w-2xl leading-relaxed">
              ARTHIQON AI unifies customers, support executives, accountants, Chartered Accountants, and
              administrators inside one connected ecosystem powered by 8 specialised AI agents, document
              intelligence, financial analysis, and human-approved workflows.
            </p>
            <div className="flex flex-wrap gap-3 mt-8">
              <Link to="/register" className="aq-btn-primary px-6 py-3 text-base">
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/platform" className="aq-btn-secondary px-6 py-3 text-base">
                Explore Platform
              </Link>
            </div>
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 mt-7 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Human-in-the-loop CA Approval</span>
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Backend-Enforced RBAC (6 Roles)</span>
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Immutable Audit Trail</span>
            </div>
          </motion.div>

          {/* Interactive Pipeline Preview Card */}
          <motion.div
            initial={{ opacity: 0, y: 20, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
            className="lg:col-span-5"
          >
            <div className="aq-card p-6 shadow-elevated border-slate-200 dark:border-navy-700">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-navy-800">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-blue-400">
                    Central AI Orchestrator
                  </div>
                  <div className="text-base font-bold text-navy-900 dark:text-white mt-0.5">
                    Document → CA Approval Pipeline
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 text-xs font-semibold">
                  8 Agents
                </span>
              </div>
              <div className="mt-4 space-y-2.5">
                {[
                  { step: '01', name: 'Customer uploads Form 16, AIS & Bank CSV', state: 'Verified', color: 'text-emerald-600' },
                  { step: '02', name: 'Document Intelligence Agent extracts fields', state: 'Page Refs', color: 'text-blue-600' },
                  { step: '03', name: 'Financial Analysis categorizes transactions', state: 'Flagged', color: 'text-violet-600' },
                  { step: '04', name: 'Tax Workpaper Assistant drafts computation', state: 'Draft v1', color: 'text-blue-600' },
                  { step: '05', name: 'Accountant reviews & verifies suggestions', state: 'Human QA', color: 'text-amber-600' },
                  { step: '06', name: 'Chartered Accountant approves before filing', state: 'Required', color: 'text-emerald-600' },
                ].map((row, idx) => (
                  <motion.div
                    key={row.step}
                    initial={{ opacity: 0, x: 10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.3, delay: 0.16 + idx * 0.05 }}
                    className="flex items-center justify-between gap-3 px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-navy-800/70 border border-slate-100 dark:border-navy-700/60"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <span className="text-xs font-mono font-bold text-slate-400">{row.step}</span>
                      <span className="text-xs sm:text-sm font-medium text-navy-900 dark:text-slate-100 truncate">
                        {row.name}
                      </span>
                    </div>
                    <span className={`text-[11px] font-bold shrink-0 ${row.color}`}>{row.state}</span>
                  </motion.div>
                ))}
              </div>
              <p className="text-[11px] text-slate-400 mt-4 leading-relaxed">
                AI never approves returns or accesses government e-filing credentials. Every suggestion is logged for qualified CA sign-off.
              </p>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Platform Overview */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-3xl font-extrabold text-navy-900 dark:text-white tracking-tight">
            One Connected Practice Ecosystem
          </h2>
          <p className="text-slate-600 dark:text-slate-400 mt-3">
            Built for Indian CA firms replacing disconnected spreadsheets, scattered emails, and manual document chases.
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            { icon: FileSearch, title: 'Document Intelligence', desc: 'Securely ingest Form 16, Form 26AS, AIS, Bank Statements, and Excel sheets with SHA-256 duplicate checks, page references, and extraction confidence.' },
            { icon: TrendingUp, title: 'Financial Analysis & Comparison', desc: 'Normalize transactions, spot salary/interest/rent indicators, flag unusual credits, and compare across assessment years objectively.' },
            { icon: Workflow, title: 'End-to-End Case Workflow', desc: 'Seamless handoffs from customer upload → AI orchestration → accountant workpapers → CA review & immutable audit trail.' },
            { icon: Users, title: 'Dedicated Role Workspaces', desc: 'Purpose-built dashboards for Customer, Support Executive, Accountant, Chartered Accountant, Admin, and Super Admin.' },
            { icon: Bot, title: 'Configurable AI Command Centre', desc: 'Monitor execution latency, retry failures, manage prompt versions, and integrate local Ollama or OpenAI-compatible providers.' },
            { icon: Lock, title: 'Security & Privacy First', desc: 'PAN masking, customer document isolation, PBKDF2 password hashing, backend RBAC checks, and read-only audit logs.' },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <motion.div
                key={item.title}
                whileHover={{ y: -3 }}
                transition={{ duration: 0.2 }}
                className="aq-card p-6 hover:shadow-elevated transition-shadow"
              >
                <div className="h-11 w-11 rounded-xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400 flex items-center justify-center mb-4">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-lg font-bold text-navy-900 dark:text-white">{item.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-2 leading-relaxed">{item.desc}</p>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* Multi-Agent AI Grid */}
      <section className="bg-navy-900 text-white py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-10">
            <div>
              <div className="text-xs font-bold uppercase tracking-widest text-violet-300">Specialised Multi-Agent Architecture</div>
              <h2 className="text-3xl font-extrabold mt-2 tracking-tight">8 Real Backend AI Agents</h2>
            </div>
            <Link to="/ai-agents" className="text-sm font-semibold text-blue-300 hover:text-white inline-flex items-center gap-1.5">
              Explore Agent Responsibilities <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {AGENTS.map((a) => (
              <div key={a.code} className="rounded-2xl bg-navy-800/80 border border-navy-700 p-5 hover:border-blue-500/60 transition">
                <span className="text-[11px] font-mono font-bold text-violet-300">{a.code}</span>
                <h3 className="text-base font-bold mt-1.5">{a.name}</h3>
                <p className="text-xs text-slate-300 mt-2 leading-relaxed">{a.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQs */}
      <section className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center mb-10">
          <h2 className="text-3xl font-extrabold text-navy-900 dark:text-white tracking-tight">
            Frequently Asked Questions
          </h2>
          <p className="text-slate-600 dark:text-slate-400 mt-2 text-sm">
            Clear answers on governance, security, AI fallback transparency, and integrations.
          </p>
        </div>
        <div className="space-y-3">
          {FAQS.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={item.q} className="aq-card overflow-hidden">
                <button
                  onClick={() => setOpenFaq(isOpen ? null : idx)}
                  className="w-full px-6 py-4 flex items-center justify-between gap-4 text-left font-semibold text-sm sm:text-base text-navy-900 dark:text-white hover:bg-slate-50 dark:hover:bg-navy-800/40 transition"
                >
                  <span>{item.q}</span>
                  <ChevronDown className={`h-4 w-4 shrink-0 text-slate-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
                </button>
                <AnimatePresence initial={false}>
                  {isOpen && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.2 }}
                      className="overflow-hidden"
                    >
                      <div className="px-6 pb-4 text-sm text-slate-600 dark:text-slate-300 leading-relaxed border-t border-slate-100 dark:border-navy-800 pt-3">
                        {item.a}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            );
          })}
        </div>
      </section>

      {/* Security & CTA */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        <div className="aq-card p-8 sm:p-12 bg-gradient-to-br from-blue-600 to-navy-900 text-white border-0 flex flex-col lg:flex-row lg:items-center justify-between gap-8">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-blue-200 mb-3">
              <ShieldCheck className="h-4 w-4" />
              Responsible Financial AI
            </div>
            <h2 className="text-3xl font-extrabold tracking-tight">Ready to modernize your CA practice?</h2>
            <p className="text-blue-100 mt-3 text-sm sm:text-base leading-relaxed">
              Launch ARTHIQON AI with seeded role accounts to explore customer onboarding, multi-agent
              document intelligence, accountant workpapers, CA approvals, and full practice administration.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 shrink-0">
            <Link to="/login" className="px-6 py-3 rounded-xl bg-white text-navy-900 font-bold text-sm hover:bg-blue-50 transition">
              Launch Platform
            </Link>
            <Link to="/contact" className="px-6 py-3 rounded-xl bg-white/15 border border-white/25 text-white font-semibold text-sm hover:bg-white/25 transition">
              Contact Team
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};
