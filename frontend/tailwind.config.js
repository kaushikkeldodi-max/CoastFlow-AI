/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ocean: {
          950: '#030b17',
          900: '#07162c',
          800: '#0c274c',
          700: '#143d73',
          600: '#1e58a2',
          500: '#2c78d4',
          400: '#4fa1f4',
          300: '#8ec4fa',
        },
        coastal: {
          teal: '#0ea5e9',
          cyan: '#06b6d4',
          emerald: '#10b981',
        }
      },
    },
  },
  plugins: [],
}

