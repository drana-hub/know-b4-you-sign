// Tailwind v3 runs as a PostCSS plugin. Autoprefixer adds vendor prefixes so we
// don't hand-write them. This is the entire CSS toolchain for Phase 0.
const config = {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
};

export default config;
