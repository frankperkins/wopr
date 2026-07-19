/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        wopr: {
          bg: '#0b1120',
          panel: '#111a2e',
          border: '#1e2a45',
          accent: '#3ddc97',
          accent2: '#5aa9ff',
          danger: '#ff5c72',
          warn: '#ffb74a',
          text: '#e6ecf5',
          subtext: '#8a97ab',
        },
      },
      fontFamily: {
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
    },
  },
  plugins: [],
}
