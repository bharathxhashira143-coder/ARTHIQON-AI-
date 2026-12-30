import React from 'react';

interface BrandLogoProps {
  compact?: boolean;
  darkText?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export const BrandLogo: React.FC<BrandLogoProps> = ({
  compact = false,
  darkText = false,
  size = 'md',
}) => {
  const iconSize = size === 'sm' ? 'h-8 w-8' : size === 'lg' ? 'h-11 w-11' : 'h-9 w-9';
  const textSize = size === 'sm' ? 'text-base' : size === 'lg' ? 'text-2xl' : 'text-lg';

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 64 64"
        fill="none"
        className={`${iconSize} shrink-0 rounded-xl shadow-sm`}
      >
        <defs>
          <linearGradient id="aqBrandGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#0F1B35" />
            <stop offset="55%" stopColor="#2563EB" />
            <stop offset="100%" stopColor="#7C3AED" />
          </linearGradient>
        </defs>
        <rect width="64" height="64" rx="16" fill="url(#aqBrandGrad)" />
        <path d="M32 13L50 47H40.5L32 29.5L23.5 47H14L32 13Z" fill="#FFFFFF" />
        <circle cx="32" cy="44" r="5" fill="#A78BFA" />
        <path d="M22 39H42" stroke="#93C5FD" strokeWidth="2.5" strokeLinecap="round" />
      </svg>
      {!compact && (
        <div className="leading-none">
          <div
            className={`${textSize} font-extrabold tracking-tight ${
              darkText ? 'text-navy-900' : 'text-navy-900 dark:text-white'
            }`}
          >
            ARTHIQON <span className="text-blue-600 dark:text-blue-400">AI</span>
          </div>
          <div className="text-[10px] font-medium tracking-wider uppercase text-slate-500 dark:text-slate-400 mt-0.5">
            Financial Operations
          </div>
        </div>
      )}
    </div>
  );
};
