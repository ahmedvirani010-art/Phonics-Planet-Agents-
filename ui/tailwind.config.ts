import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./index.html', './src/**/*.{ts,js}'],
  theme: {
    extend: {
      colors: {
        paper: 'var(--bg-paper)',
        surface: 'var(--bg-surface)',
        subtle: 'var(--bg-subtle)',
        cream: '#FCFBF8',
        stone: 'var(--border-stone)',
        'stone-2': '#EAE4DB',
        'stone-3': '#E3DCD2',
        'stone-thumb': '#D9D1C6',
        ink: 'var(--ink-primary)',
        'ink-2': 'var(--ink-secondary)',
        'ink-muted': '#4B5751',
        'ink-hover': '#2B3D35',
        terra: {
          DEFAULT: 'var(--accent-terracotta)',
          hover: 'var(--accent-terracotta-hover)',
          soft: '#F4E9E2',
          bg: '#FBF0EB',
          border: '#F0CFC2',
          ink: '#B94E28',
        },
        sage: {
          DEFAULT: 'var(--status-sage)',
          hover: '#236347',
          bg: '#E9F5EF',
          border: '#C6E6D6',
          ink: '#1F6144',
          light: '#73C69D',
        },
        amber: {
          DEFAULT: 'var(--status-amber)',
          bg: '#FDF3E5',
          border: '#F2D7B1',
          ink: '#9F5F11',
        },
        crimson: {
          DEFAULT: 'var(--status-crimson)',
          bg: '#FCECEB',
          border: '#F3C4C2',
          ink: '#A62B28',
        },
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        editorial: ['Georgia', 'Times New Roman', 'serif'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(28, 42, 36, 0.03)',
      },
      borderRadius: {
        card: '14px',
      },
    },
  },
  plugins: [],
};

export default config;
