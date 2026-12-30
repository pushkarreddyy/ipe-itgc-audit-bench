import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  site: 'https://pushkarreddyy.github.io',
  base: '/ipe-itgc-audit-bench',
  integrations: [react()],
  vite: {
    plugins: [tailwindcss()],
  },
});
