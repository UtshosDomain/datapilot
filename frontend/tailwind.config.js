/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './app/**/*.{js,ts,jsx,tsx}',
    './pages/**/*.{js,ts,jsx,tsx}',
    './components/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      fontFamily: {
        display: ['var(--font-display)', 'system-ui', 'sans-serif'],
        sans: ['var(--font-body)', 'system-ui', 'sans-serif'],
      },
      colors: {
        night: {
          950: '#040613',
          900: '#070B1E',
          800: '#0B1128',
          700: '#101832',
        },
        primary: {
          DEFAULT: '#6366f1',
          soft: '#818cf8',
        },
        secondary: '#a855f7',
        accent: '#22d3ee',
      },
      boxShadow: {
        glow: '0 0 60px -12px rgba(99, 102, 241, 0.45)',
        'glow-lg': '0 0 120px -20px rgba(139, 92, 246, 0.5)',
        card: '0 20px 60px -30px rgba(2, 6, 23, 0.9)',
      },
      animation: {
        'float': 'float 7s ease-in-out infinite',
        'float-slow': 'float 11s ease-in-out infinite',
        'gradient-x': 'gradient-x 6s ease infinite',
        'pulse-glow': 'pulse-glow 4s ease-in-out infinite',
        'fade-up': 'fade-up 0.7s ease-out both',
        'bar-grow': 'bar-grow 1.4s cubic-bezier(0.22, 1, 0.36, 1) both',
        'spin-slow': 'spin 12s linear infinite',
        'shimmer': 'shimmer 2.8s linear infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-18px)' },
        },
        'gradient-x': {
          '0%, 100%': { backgroundPosition: '0% 50%' },
          '50%': { backgroundPosition: '100% 50%' },
        },
        'pulse-glow': {
          '0%, 100%': { opacity: '0.55' },
          '50%': { opacity: '1' },
        },
        'fade-up': {
          from: { opacity: '0', transform: 'translateY(24px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        'bar-grow': {
          from: { transform: 'scaleY(0.05)' },
          to: { transform: 'scaleY(1)' },
        },
        shimmer: {
          from: { backgroundPosition: '-200% 0' },
          to: { backgroundPosition: '200% 0' },
        },
      },
    },
  },
  plugins: [],
};
