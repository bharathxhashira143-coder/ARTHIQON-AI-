import React, { createContext, useContext, useEffect, useState } from 'react';

export type ThemeMode = 'light' | 'dark' | 'system';
export type AccentColor =
  | 'blue'
  | 'navy'
  | 'violet'
  | 'teal'
  | 'emerald'
  | 'cyan'
  | 'burgundy'
  | 'graphite';

export const ACCENT_OPTIONS: { key: AccentColor; label: string; swatch: string }[] = [
  { key: 'blue', label: 'Royal Blue', swatch: 'bg-blue-600' },
  { key: 'navy', label: 'Navy', swatch: 'bg-[#1c3762]' },
  { key: 'violet', label: 'Violet', swatch: 'bg-violet-600' },
  { key: 'teal', label: 'Teal', swatch: 'bg-teal-600' },
  { key: 'emerald', label: 'Emerald', swatch: 'bg-emerald-600' },
  { key: 'cyan', label: 'Cyan', swatch: 'bg-cyan-600' },
  { key: 'burgundy', label: 'Burgundy', swatch: 'bg-rose-900' },
  { key: 'graphite', label: 'Graphite', swatch: 'bg-slate-700' },
];

interface ThemeContextValue {
  theme: ThemeMode;
  accent: AccentColor;
  isDark: boolean;
  setTheme: (t: ThemeMode) => void;
  setAccent: (a: AccentColor) => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [theme, setThemeState] = useState<ThemeMode>(
    () => (localStorage.getItem('aq_theme') as ThemeMode) || 'light'
  );
  const [accent, setAccentState] = useState<AccentColor>(() => {
    const saved = localStorage.getItem('aq_accent') as AccentColor | null;
    if (saved && ACCENT_OPTIONS.some((o) => o.key === saved)) return saved;
    return 'blue';
  });
  const [systemDark, setSystemDark] = useState(
    () => typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
  );

  useEffect(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return;
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const handler = (e: MediaQueryListEvent) => setSystemDark(e.matches);
    mq.addEventListener('change', handler);
    return () => mq.removeEventListener('change', handler);
  }, []);

  const isDark = theme === 'dark' || (theme === 'system' && systemDark);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle('dark', isDark);
    if (accent === 'blue') {
      root.removeAttribute('data-accent');
    } else {
      root.setAttribute('data-accent', accent);
    }
    localStorage.setItem('aq_theme', theme);
    localStorage.setItem('aq_accent', accent);
  }, [theme, accent, isDark]);

  return (
    <ThemeContext.Provider
      value={{
        theme,
        accent,
        isDark,
        setTheme: setThemeState,
        setAccent: setAccentState,
      }}
    >
      {children}
    </ThemeContext.Provider>
  );
};

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error('useTheme must be used inside ThemeProvider');
  return ctx;
}
