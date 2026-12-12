/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          bg: "#0B1120",
          surface: "#0F172A",
          card: "#1E293B",
          border: "#334155"
        },
        cyan: {
          glow: "#00D4FF",
          DEFAULT: "#06B6D4"
        },
        electric: {
          blue: "#0066FF"
        },
        purple: {
          glow: "#7C3AED",
          DEFAULT: "#8B5CF6"
        },
        alert: {
          green: "#00E676",
          amber: "#FFB300",
          red: "#FF4444"
        }
      },
      boxShadow: {
        'glow-cyan': '0 0 20px -2px rgba(0, 212, 255, 0.4)',
        'glow-purple': '0 0 20px -2px rgba(124, 58, 237, 0.4)',
        'glow-bulb': '0 0 50px 10px rgba(255, 215, 0, 0.6)'
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'glow': 'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        glow: {
          '0%': { filter: 'drop-shadow(0 0 5px rgba(0, 212, 255, 0.5))' },
          '100%': { filter: 'drop-shadow(0 0 20px rgba(0, 212, 255, 0.9))' }
        }
      }
    },
  },
  plugins: [],
}
