/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['"Playfair Display"', 'Georgia', 'serif'],
      },
      colors: {
        royal: {
          950: '#131033',
          900: '#1E1B4B',
          800: '#2E2A6E',
          700: '#3E3891',
          600: '#4F46E5',
          50: '#EEF2FF',
        },
        gold: {
          600: '#B8860B',
          500: '#C99A2E',
          400: '#D4AF37',
          100: '#FBF3DC',
          50: '#FEFBF1',
        },
        ivory: '#FAF8F5',
      },
      boxShadow: {
        soft: '0 4px 20px -4px rgba(30, 27, 75, 0.08)',
        card: '0 1px 3px rgba(30, 27, 75, 0.05), 0 6px 16px -6px rgba(30, 27, 75, 0.06)',
      },
    },
  },
  plugins: [],
}
