/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        dark: { 900: '#0a0a0f', 800: '#12121a', 700: '#1a1a25', 600: '#22222f' },
        threat: {
          GREEN: '#22c55e',
          AMBER: '#f59e0b',
          RED: '#ef4444',
          BLACK: '#1f1f1f',
        }
      }
    }
  },
  plugins: [],
}
