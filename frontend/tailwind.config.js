/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        navy: {
          50: '#f0f4fa',
          100: '#dce5f2',
          200: '#b9cbe5',
          300: '#8aa7d1',
          400: '#567eb8',
          500: '#355e9c',
          600: '#25477d',
          700: '#1c3762',
          800: '#152949',
          900: '#0f1b35',
          950: '#081021',
        },
        accent: {
          DEFAULT: 'var(--accent)',
          hover: 'var(--accent-hover)',
          soft: 'var(--accent-soft)',
          foreground: 'var(--accent-foreground)',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(15, 27, 53, 0.05), 0 1px 2px rgba(15, 27, 53, 0.03)',
        elevated: '0 10px 30px -10px rgba(15, 27, 53, 0.12)',
      },
    },
  },
  plugins: [],
};
