import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { StatusBadge, StatCard, formatINR, EmptyState } from '../components/UI';
import { ACCENT_OPTIONS, ThemeProvider, useTheme } from '../context/ThemeContext';
import { HomePage } from '../pages/public/HomePage';

describe('ARTHIQON AI Frontend Components', () => {
  it('formats INR currency properly', () => {
    expect(formatINR(125000)).toBe('₹1,25,000');
    expect(formatINR(0)).toBe('₹0');
  });

  it('renders StatusBadge with normalized text', () => {
    render(<StatusBadge status="pending_ca_review" />);
    expect(screen.getByText('pending ca review')).toBeInTheDocument();
  });

  it('renders StatCard and EmptyState', () => {
    render(
      <div>
        <StatCard title="Active Cases" value={12} subtitle="In progress" icon={<span>IC</span>} />
        <EmptyState title="No Documents" description="Upload your Form 16 to begin." />
      </div>
    );
    expect(screen.getByText('Active Cases')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('No Documents')).toBeInTheDocument();
  });

  it('exposes all 8 required enterprise accent colors', () => {
    const labels = ACCENT_OPTIONS.map((o) => o.label);
    expect(labels).toEqual([
      'Royal Blue',
      'Navy',
      'Violet',
      'Teal',
      'Emerald',
      'Cyan',
      'Burgundy',
      'Graphite',
    ]);
  });

  it('ThemeProvider initializes default light theme and accent', () => {
    const Consumer = () => {
      const { theme, accent } = useTheme();
      return <span>{`${theme}:${accent}`}</span>;
    };
    render(
      <ThemeProvider>
        <Consumer />
      </ThemeProvider>
    );
    expect(screen.getByText('light:blue')).toBeInTheDocument();
  });

  it('HomePage renders official branding, tagline, CTA buttons, and FAQs', () => {
    render(
      <MotionConfig reducedMotion="user">
        <MemoryRouter>
          <HomePage />
        </MemoryRouter>
      </MotionConfig>
    );
    expect(screen.getByText(/Think Smarter\./i)).toBeInTheDocument();
    expect(screen.getByText('Get Started')).toBeInTheDocument();
    expect(screen.getByText('Explore Platform')).toBeInTheDocument();
    expect(screen.getByText('8 Real Backend AI Agents')).toBeInTheDocument();
    expect(screen.getByText('Frequently Asked Questions')).toBeInTheDocument();
  });
});
