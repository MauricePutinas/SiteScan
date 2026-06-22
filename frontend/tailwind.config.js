/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          900: "#06080f",
          800: "#0a0e1a",
          700: "#0f1424",
          600: "#161c30",
        },
        glow: {
          cyan: "#22d3ee",
          violet: "#a855f7",
          pink: "#ec4899",
          red: "#ef4444",
          amber: "#f59e0b",
          green: "#22c55e",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(34,211,238,0.15), 0 8px 40px -8px rgba(34,211,238,0.25)",
      },
    },
  },
  plugins: [],
};
