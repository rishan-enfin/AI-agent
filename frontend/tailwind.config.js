/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        rm: {
          bg: '#ffffff',
          bgAlt: '#faf8f6',
          surface: 'rgba(255, 255, 255, 0.95)',
          surfaceSolid: '#ffffff',
          surfaceHover: '#f5f3f0',
          border: 'rgba(0, 0, 0, 0.07)',
          borderHover: 'rgba(0, 0, 0, 0.14)',
          primary: '#7c5cfc',
          primaryHover: '#6b4ce6',
          primaryMuted: 'rgba(124, 92, 252, 0.08)',
          accent: '#f47458',
          accentHover: '#e5624a',
          accentMuted: 'rgba(244, 116, 88, 0.08)',
          success: '#2ac485',
          successMuted: 'rgba(42, 196, 133, 0.08)',
          danger: '#f44336',
          dangerHover: '#d32f2f',
          dangerMuted: 'rgba(244, 67, 54, 0.06)',
          text: '#1a1a2e',
          textMuted: '#6b7280',
          textDim: '#9ca3af',
          glow: 'rgba(124, 92, 252, 0.12)',
        },
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-card': 'linear-gradient(135deg, rgba(124, 92, 252, 0.02), rgba(244, 116, 88, 0.01), transparent)',
        'gradient-accent': 'linear-gradient(135deg, #7c5cfc, #a78bfa)',
        'gradient-gold': 'linear-gradient(135deg, #f59e0b, #fbbf24)',
        'gradient-success': 'linear-gradient(135deg, #2ac485, #34d399)',
        'gradient-danger': 'linear-gradient(135deg, #f44336, #f47458)',
      },
      boxShadow: {
        'glow-sm': '0 0 12px rgba(124, 92, 252, 0.06)',
        'glow-md': '0 0 24px rgba(124, 92, 252, 0.08)',
        'glow-lg': '0 0 40px rgba(124, 92, 252, 0.1)',
        'card': '0 1px 2px rgba(0, 0, 0, 0.03), 0 2px 8px rgba(0, 0, 0, 0.03)',
        'card-hover': '0 4px 16px rgba(0, 0, 0, 0.06)',
        'modal': '0 16px 48px rgba(0, 0, 0, 0.1)',
        'soft': '0 1px 4px rgba(0, 0, 0, 0.04)',
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.3s ease-out',
        'slide-in-left': 'slideInLeft 0.25s ease-out',
        'scale-in': 'scaleIn 0.2s ease-out',
        'pulse-soft': 'pulseSoft 2s ease-in-out infinite',
        'shimmer': 'shimmer 2s linear infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideInLeft: {
          '0%': { opacity: '0', transform: 'translateX(-16px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        scaleIn: {
          '0%': { opacity: '0', transform: 'scale(0.95)' },
          '100%': { opacity: '1', transform: 'scale(1)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.7' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
    },
  },
  plugins: [],
}
