import React, { useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { Menu, Moon, Sun, X } from 'lucide-react';
import { BrandLogo } from './BrandLogo';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { ROLE_HOME } from '../types';

const NAV = [
  { to: '/platform', label: 'Platform' },
  { to: '/features', label: 'Features' },
  { to: '/ai-agents', label: 'AI Agents' },
  { to: '/services', label: 'Services' },
  { to: '/security', label: 'Security' },
  { to: '/about', label: 'About' },
  { to: '/contact', label: 'Contact' },
];

export const PublicLayout: React.FC = () => {
  const { isDark, setTheme } = useTheme();
  const { user } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-navy-950 text-navy-900 dark:text-slate-100">
      <header className="sticky top-0 z-40 backdrop-blur-md bg-white/85 dark:bg-navy-950/85 border-b border-slate-200/70 dark:border-navy-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="shrink-0">
            <BrandLogo />
          </Link>

          <nav className="hidden lg:flex items-center gap-1">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `px-3 py-2 rounded-lg text-sm font-medium transition ${
                    isActive
                      ? 'text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/50'
                      : 'text-slate-600 dark:text-slate-300 hover:text-navy-900 dark:hover:text-white'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setTheme(isDark ? 'light' : 'dark')}
              aria-label="Toggle theme"
              className="p-2 rounded-xl border border-slate-200 dark:border-navy-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800 transition"
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {user ? (
              <Link to={ROLE_HOME[user.role]} className="aq-btn-primary hidden sm:inline-flex">
                Open Workspace
              </Link>
            ) : (
              <div className="hidden sm:flex items-center gap-2">
                <Link to="/login" className="aq-btn-secondary">
                  Sign In
                </Link>
                <Link to="/register" className="aq-btn-primary">
                  Get Started
                </Link>
              </div>
            )}

            <button
              onClick={() => setOpen((v) => !v)}
              className="lg:hidden p-2 rounded-xl border border-slate-200 dark:border-navy-700"
            >
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {open && (
          <div className="lg:hidden border-t border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 px-4 py-3 space-y-1">
            {NAV.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setOpen(false)}
                className="block px-3 py-2 rounded-lg text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-navy-800"
              >
                {item.label}
              </Link>
            ))}
            <div className="pt-2 flex gap-2">
              {user ? (
                <Link to={ROLE_HOME[user.role]} onClick={() => setOpen(false)} className="aq-btn-primary w-full">
                  Open Workspace
                </Link>
              ) : (
                <>
                  <Link to="/login" onClick={() => setOpen(false)} className="aq-btn-secondary flex-1">
                    Sign In
                  </Link>
                  <Link to="/register" onClick={() => setOpen(false)} className="aq-btn-primary flex-1">
                    Register
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="bg-navy-900 text-slate-300 border-t border-navy-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 grid grid-cols-1 md:grid-cols-4 gap-8">
          <div className="md:col-span-2">
            <div className="inline-flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-blue-600 to-violet-600 flex items-center justify-center font-extrabold text-white">
                AQ
              </div>
              <div>
                <div className="text-lg font-extrabold text-white">ARTHIQON AI</div>
                <div className="text-xs text-blue-300">Think Smarter. Process Faster. Operate Better.</div>
              </div>
            </div>
            <p className="text-sm text-slate-400 mt-4 max-w-md leading-relaxed">
              Intelligent Financial Operations & AI Practice Automation Platform engineered for Indian
              Chartered Accountant firms, accountants, tax professionals, business administrators, and clients.
            </p>
            <p className="text-xs text-slate-500 mt-4">
              AI assists human professionals and never replaces independent CA judgement or statutory responsibility.
            </p>
          </div>
          <div>
            <h4 className="text-sm font-semibold text-white mb-3">Platform</h4>
            <ul className="space-y-2 text-sm text-slate-400">
              <li><Link to="/platform" className="hover:text-white">Platform Overview</Link></li>
              <li><Link to="/features" className="hover:text-white">Core Features</Link></li>
              <li><Link to="/ai-agents" className="hover:text-white">Multi-Agent Ecosystem</Link></li>
              <li><Link to="/services" className="hover:text-white">Tax Services</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="text-sm font-semibold text-white mb-3">Company & Access</h4>
            <ul className="space-y-2 text-sm text-slate-400">
              <li><Link to="/security" className="hover:text-white">Security & Privacy</Link></li>
              <li><Link to="/about" className="hover:text-white">About ARTHIQON AI</Link></li>
              <li><Link to="/contact" className="hover:text-white">Contact</Link></li>
              <li><Link to="/login" className="hover:text-white">Sign In</Link></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-navy-800 py-4 text-center text-xs text-slate-500">
          © {new Date().getFullYear()} ARTHIQON AI. All rights reserved.
        </div>
      </footer>
    </div>
  );
};
