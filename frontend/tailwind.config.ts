import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#081828',
          900: '#0F2942',
          800: '#173A5E',
          700: '#214E7A',
          100: '#E8EFF6',
          50: '#F3F7FB',
        },
        saffron: {
          700: '#B45309',
          600: '#C25E0A',
          500: '#D97706',
          100: '#FEF3C7',
          50: '#FFFBEB',
        },
        tealaccent: {
          700: '#0F766E',
          600: '#0D9488',
          100: '#CCFBF1',
          50: '#F0FDFA',
        },
        govgreen: {
          700: '#15803D',
          100: '#DCFCE7',
          50: '#F0FDF4',
        },
      },
      fontFamily: {
        sans: ['"Inter"', '"Noto Sans Devanagari"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
} satisfies Config;
