/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: "#006666",
          dark: "#004d4d",
          darker: "#003636",
          light: "#e6f2f2",
          tint: "#f2f8f8",
        },
        ink: "#0a0a0a",
        paper: "#ffffff",
        mute: "#6b7280",
        line: "#e5e7eb",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui"],
        serif: ["var(--font-serif)", "ui-serif", "Georgia"],
      },
      letterSpacing: {
        tightest: "-0.04em",
      },
      boxShadow: {
        soft: "0 1px 2px rgba(0,0,0,0.04), 0 4px 24px -8px rgba(0,0,0,0.08)",
      },
    },
  },
  plugins: [],
};
