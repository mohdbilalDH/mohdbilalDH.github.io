import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { readFileSync, writeFileSync } from 'node:fs';

// 長恨 1927 release gate (decision D21): unless JH_STAGING=1, the public download keeps issue 2
// (the 2009 re-typeset text) as catalogue fields only, with no blocks or text.
const janghanGate = {
  name: 'janghan-release-gate',
  hooks: {
    'astro:build:done': ({ dir }) => {
      if (process.env.JH_STAGING === '1') return;
      const f = new URL('janghan/data/v2/items.json', dir);
      const d = JSON.parse(readFileSync(f, 'utf8'));
      d.jh02 = (d.jh02 ?? []).map(({ id, kind, title, start, end }) => ({ id, kind, title, start, end, text: 'withheld until the 2009 editors consent or a 1927 copy is obtained' }));
      writeFileSync(f, JSON.stringify(d));
    },
  },
};

// Production site URL. Update `site` if a custom domain is attached later —
// canonical URLs, the sitemap, and OG tags all derive from it.
export default defineConfig({
  output: 'static',
  site: 'https://mohdbilaldh.github.io',
  base: '/',
  trailingSlash: 'ignore',
  integrations: [sitemap(), janghanGate],
  // Stubs for the briefly-live redesign URLs → their equivalents in the
  // restored structure (static meta-refresh; GitHub Pages has no server redirects).
  redirects: {
    '/notes': '/',
    '/projects/hallyu-press': '/projects/hallyu-indian-press',
    // Retired 2026-09-15: the figures live inside the projects that argue from them.
    '/visualizations': '/projects',
    // 2026-12-09: the 長恨 edition is its own project page.
    '/projects/janghan': '/janghan/',
    '/projects/janghan/data': '/janghan/method/',
  },
});
