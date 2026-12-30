import React, { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  Briefcase,
  Building2,
  CheckSquare,
  CreditCard,
  FileSpreadsheet,
  FileText,
  FolderKanban,
  HeadphonesIcon,
  History,
  LayoutDashboard,
  Lock,
  LogOut,
  Mail,
  Menu,
  Moon,
  ScrollText,
  Settings,
  ShieldCheck,
  Sliders,
  Sun,
  Upload,
  UserCheck,
  UserCircle,
  Users,
  Wallet,
  X,
} from 'lucide-react';
import { BrandLogo } from './BrandLogo';
import { useAuth } from '../context/AuthContext';
import { ACCENT_OPTIONS, useTheme } from '../context/ThemeContext';
import { apiFetch } from '../api/client';
import { ROLE_LABELS, type UserRole } from '../types';

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const SIDEBAR_MENUS: Record<UserRole, { group: string; items: NavItem[] }[]> = {
  customer: [
    {
      group: 'Customer Portal',
      items: [
        { to: '/customer/dashboard', label: 'Overview', icon: LayoutDashboard },
        { to: '/customer/cases', label: 'My Cases', icon: Briefcase },
        { to: '/customer/documents', label: 'My Documents', icon: FileText },
        { to: '/customer/upload', label: 'Upload Documents', icon: Upload },
        { to: '/customer/support', label: 'AI Support & Queries', icon: HeadphonesIcon },
        { to: '/customer/notifications', label: 'Notifications', icon: Bell },
        { to: '/customer/payments', label: 'Payments & Invoices', icon: CreditCard },
        { to: '/operations/challans', label: 'Tax Challans', icon: FileSpreadsheet },
        { to: '/operations/kb', label: 'Help & FAQs (KB)', icon: FolderKanban },
        { to: '/customer/profile', label: 'Profile', icon: UserCircle },
        { to: '/customer/settings', label: 'Settings', icon: Settings },
      ],
    },
  ],
  support: [
    {
      group: 'Support Desk',
      items: [
        { to: '/support/dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/support/queries', label: 'Customer Queries', icon: HeadphonesIcon },
        { to: '/support/customers', label: 'Customers', icon: Users },
        { to: '/support/cases', label: 'Cases', icon: Briefcase },
        { to: '/operations/exceptions', label: 'Exception Queue', icon: ShieldCheck },
        { to: '/operations/kb', label: 'Knowledge Base', icon: FolderKanban },
      ],
    },
    {
      group: 'Intelligence',
      items: [
        { to: '/admin/ai-monitoring', label: 'AI Command Centre', icon: Activity },
      ],
    },
  ],
  accountant: [
    {
      group: 'Accountant Workspace',
      items: [
        { to: '/accountant/dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/accountant/cases', label: 'Assigned Cases', icon: Briefcase },
        { to: '/accountant/documents', label: 'Document Review', icon: FileText },
        { to: '/accountant/financial-analysis', label: 'Financial Analysis', icon: FileSpreadsheet },
        { to: '/accountant/workpapers', label: 'Tax Workpapers', icon: FolderKanban },
        { to: '/operations/checklists', label: 'Doc Checklists', icon: CheckSquare },
        { to: '/operations/challans', label: 'Tax Challans', icon: Wallet },
        { to: '/operations/exceptions', label: 'Exceptions', icon: ShieldCheck },
        { to: '/accountant/tasks', label: 'Tasks & Checklists', icon: CheckSquare },
      ],
    },
    {
      group: 'AI Operations',
      items: [
        { to: '/admin/ai-monitoring', label: 'AI Command Centre', icon: Activity },
        { to: '/admin/ai-agents', label: 'AI Agents', icon: Bot },
      ],
    },
  ],
  ca: [
    {
      group: 'CA Review Workspace',
      items: [
        { to: '/ca/dashboard', label: 'CA Dashboard', icon: LayoutDashboard },
        { to: '/ca/reviews', label: 'Pending Reviews', icon: ShieldCheck },
        { to: '/ca/approvals', label: 'Approval Queue', icon: CheckSquare },
        { to: '/ca/history', label: 'Approval History', icon: History },
      ],
    },
    {
      group: 'Operations & AI',
      items: [
        { to: '/accountant/financial-analysis', label: 'Financial Analysis', icon: FileSpreadsheet },
        { to: '/admin/ai-monitoring', label: 'AI Command Centre', icon: Activity },
        { to: '/admin/audit-logs', label: 'Audit Logs', icon: ScrollText },
      ],
    },
  ],
  operations_manager: [
    {
      group: 'Operations Control',
      items: [
        { to: '/operations/exceptions', label: 'Exception Queue', icon: ShieldCheck },
        { to: '/operations/checklists', label: 'Doc Checklists', icon: CheckSquare },
        { to: '/operations/challans', label: 'Tax Challans', icon: Wallet },
        { to: '/operations/kb', label: 'Knowledge Base', icon: FolderKanban },
        { to: '/admin/cases', label: 'All Cases', icon: Briefcase },
        { to: '/admin/ai-monitoring', label: 'AI Command Centre', icon: Activity },
        { to: '/admin/audit-logs', label: 'Audit Logs', icon: ScrollText },
      ],
    },
  ],
  auditor: [
    {
      group: 'Security & Audit (Read-Only)',
      items: [
        { to: '/admin/audit-logs', label: 'Audit Logs', icon: ScrollText },
        { to: '/operations/exceptions', label: 'Exception Queue', icon: ShieldCheck },
        { to: '/admin/ai-monitoring', label: 'AI Monitoring', icon: Activity },
      ],
    },
  ],
  admin: [
    {
      group: 'Administration',
      items: [
        { to: '/admin/dashboard', label: 'Admin Overview', icon: LayoutDashboard },
        { to: '/admin/users', label: 'Users', icon: Users },
        { to: '/admin/employees', label: 'Employees', icon: UserCheck },
        { to: '/admin/customers', label: 'Customers', icon: UserCircle },
        { to: '/admin/cases', label: 'Cases', icon: Briefcase },
        { to: '/admin/documents', label: 'Documents', icon: FileText },
      ],
    },
    {
      group: 'Multi-Agent AI',
      items: [
        { to: '/admin/ai-monitoring', label: 'AI Command Centre', icon: Activity },
        { to: '/admin/ai-agents', label: 'AI Agents Config', icon: Bot },
      ],
    },
    {
      group: 'Finance & System',
      items: [
        { to: '/admin/finance', label: 'Finance & Invoices', icon: Wallet },
        { to: '/operations/challans', label: 'Tax Challans', icon: FileSpreadsheet },
        { to: '/operations/checklists', label: 'Doc Checklists', icon: CheckSquare },
        { to: '/operations/exceptions', label: 'Exception Queue', icon: ShieldCheck },
        { to: '/operations/kb', label: 'Knowledge Base', icon: FolderKanban },
        { to: '/admin/payments', label: 'Payments', icon: CreditCard },
        { to: '/admin/notifications', label: 'Notifications & Email', icon: Mail },
        { to: '/admin/reports', label: 'Reports & Exports', icon: BarChart3 },
        { to: '/admin/audit-logs', label: 'Audit Logs', icon: ScrollText },
        { to: '/admin/roles', label: 'Role Policies', icon: Lock },
        { to: '/admin/settings', label: 'System Settings', icon: Settings },
      ],
    },
  ],
  super_admin: [
    {
      group: 'Super Admin',
      items: [
        { to: '/super-admin/dashboard', label: 'Global Overview', icon: LayoutDashboard },
        { to: '/super-admin/organisations', label: 'Organisations', icon: Building2 },
        { to: '/super-admin/system', label: 'System Health', icon: Activity },
        { to: '/super-admin/security', label: 'Security Posture', icon: ShieldCheck },
        { to: '/super-admin/configuration', label: 'Configuration', icon: Sliders },
      ],
    },
    {
      group: 'Admin Control',
      items: [
        { to: '/admin/dashboard', label: 'Admin Dashboard', icon: BarChart3 },
        { to: '/admin/users', label: 'Users', icon: Users },
        { to: '/admin/ai-monitoring', label: 'AI Command Centre', icon: Bot },
        { to: '/admin/cases', label: 'All Cases', icon: Briefcase },
        { to: '/admin/audit-logs', label: 'Audit Logs', icon: ScrollText },
        { to: '/admin/settings', label: 'Settings', icon: Settings },
      ],
    },
  ],
};

export const AppShell: React.FC = () => {
  const { user, logout } = useAuth();
  const { isDark, setTheme, accent, setAccent } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (!user) return;
    let active = true;
    const loadCount = () => {
      apiFetch<{ unread: number }>('/api/customer/notifications/unread-count')
        .then((res) => {
          if (active) setUnreadCount(res.unread || 0);
        })
        .catch(() => {});
    };
    loadCount();
    const timer = setInterval(loadCount, 30000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [user]);

  if (!user) return null;
  const groups = SIDEBAR_MENUS[user.role] || [];

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-navy-950 text-navy-900 dark:text-slate-100 overflow-x-hidden">
      {/* Mobile overlay */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-30 bg-navy-950/50 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}
      </AnimatePresence>

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-40 h-screen w-64 shrink-0 bg-white dark:bg-navy-900 border-r border-slate-200/80 dark:border-navy-800 flex flex-col transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-slate-200/70 dark:border-navy-800">
          <Link to="/" onClick={() => setSidebarOpen(false)}>
            <BrandLogo size="sm" />
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1 text-slate-400 hover:text-navy-900 dark:hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {groups.map((grp) => (
            <div key={grp.group}>
              <div className="px-3 mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                {grp.group}
              </div>
              <div className="space-y-0.5">
                {grp.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      onClick={() => setSidebarOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition-all ${
                          isActive
                            ? 'aq-nav-active'
                            : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800 hover:text-navy-900 dark:hover:text-white'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-200/70 dark:border-navy-800">
          <div className="flex items-center gap-2.5 px-2.5 py-2 rounded-xl bg-slate-50 dark:bg-navy-800/70">
            <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-navy-900 to-blue-600 text-white font-bold text-xs flex items-center justify-center shrink-0">
              {user.avatar_initials}
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-xs font-bold truncate text-navy-900 dark:text-white">{user.full_name}</div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                {ROLE_LABELS[user.role]}
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 h-16 bg-white/85 dark:bg-navy-900/85 backdrop-blur-md border-b border-slate-200/70 dark:border-navy-800 px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-slate-200 dark:border-navy-700"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <span className="inline-flex h-2 w-2 rounded-full bg-emerald-500" />
              <span className="font-semibold text-navy-900 dark:text-slate-200">ARTHIQON AI</span>
              <span>•</span>
              <span>{ROLE_LABELS[user.role]} Workspace</span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* 8-Accent switcher */}
            <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800/50">
              {ACCENT_OPTIONS.map((opt) => (
                <button
                  key={opt.key}
                  onClick={() => setAccent(opt.key)}
                  title={`Accent: ${opt.label}`}
                  aria-label={`Accent color ${opt.label}`}
                  className={`h-3.5 w-3.5 rounded-full ${opt.swatch} transition ${
                    accent === opt.key ? 'ring-2 ring-offset-2 ring-slate-400 dark:ring-offset-navy-900 scale-110' : 'opacity-65 hover:opacity-100'
                  }`}
                />
              ))}
            </div>

            <button
              onClick={() => setTheme(isDark ? 'light' : 'dark')}
              aria-label="Toggle theme"
              className="p-2 rounded-xl border border-slate-200 dark:border-navy-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800 transition"
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <Link
              to="/notifications"
              className="relative p-2 rounded-xl border border-slate-200 dark:border-navy-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800 transition"
              title="Notifications"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-rose-600 text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadCount > 99 ? '99+' : unreadCount}
                </span>
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 aq-page-enter max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>

      {/* Floating AI Assistant Quick-Launcher (hidden when already on /chat) */}
      {location.pathname !== '/chat' && (
        <Link
          to="/chat"
          title="Open ARTHIQON AI Assistant"
          aria-label="Open ARTHIQON AI Assistant"
          className="fixed bottom-5 right-5 z-30 inline-flex items-center gap-2 px-4 py-3 rounded-full aq-accent-bg text-white shadow-elevated hover:scale-105 active:scale-95 transition-transform text-sm font-semibold"
        >
          <Bot className="h-4 w-4" />
          <span className="hidden sm:inline">AI Chat</span>
        </Link>
      )}
    </div>
  );
};
