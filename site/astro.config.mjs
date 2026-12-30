// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import react from '@astrojs/react';

export default defineConfig({
  site: 'https://pushkarreddyy.github.io',
  base: '/ipe-itgc-audit-bench',
  integrations: [
    starlight({
      title: 'ipe-itgc-audit-bench',
      description: 'Deterministic IPE & ITGC Audit Evidence Benchmark',
      social: [
        {
          icon: 'github',
          label: 'GitHub',
          href: 'https://github.com/pushkarreddyy/ipe-itgc-audit-bench',
        },
      ],
      customCss: ['./src/styles/custom.css'],
      head: [
        {
          tag: 'script',
          content:
            "try{if(!localStorage.getItem('starlight-theme')){localStorage.setItem('starlight-theme','light');document.documentElement.dataset.theme='light';}}catch(e){}",
        },
      ],
      sidebar: [
        {
          label: 'Methodology',
          items: [{ label: 'Three-Gate Audit Pipeline', slug: 'methodology/three-gates' }],
        },
        {
          label: 'Evaluation Benchmark',
          items: [{ label: '49-Packet Leaderboard (19 Runs)', slug: 'benchmark/leaderboard' }],
        },
        {
          label: 'Audit Artifacts',
          items: [
            { label: 'Workpapers & CCCER Memos', slug: 'workpapers/cases' },
            { label: 'Framework Crosswalks & OSCAL', slug: 'compliance/crosswalks' },
          ],
        },
      ],
    }),
    react(),
  ],
});
