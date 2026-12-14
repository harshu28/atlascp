/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        atlas: {
          50:  '#f0f4ff',
          100: '#e0e9ff',
          500: '#3b6bff',
          600: '#2d5be0',
          700: '#1e44c0',
          800: '#1a3ba0',
          900: '#152f80',
        },
      },
    },
  },
  plugins: [],
}
