# IPE-ITGC-Audit-Bench Documentation Site

Static documentation, benchmark explorer, and workpaper reference built with Astro Starlight.

## Build Commands

```bash
npm install
npm run prebuild
npm run build
```

`npm run prebuild` runs `scripts/prepare-data.mjs` to export leaderboard runs, redacted workpapers, and framework crosswalks into `src/data/` and `public/`.
