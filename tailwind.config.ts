import type { Config } from "tailwindcss";

const config: Config = {
  // Only scan the directories that actually contain class names. Keeping this
  // tight makes Tailwind's production purge fast and the CSS bundle small.
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        // `--font-inter` is injected by next/font in app/layout.tsx.
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
