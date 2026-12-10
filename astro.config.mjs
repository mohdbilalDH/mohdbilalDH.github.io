import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { readFileSync, writeFileSync } from 'node:fs';

// 長恨 1927 release gate (decisions D21, D27). Issue 2's text lives only in the git-ignored
// src/data/jh/private/. A staging build (JH_STAGING=1) puts it back into the download that search
// reads; the public build keeps issue 2 as catalogue fields (and cuts it again here as a backstop).
const janghanGate = {
  name: 'janghan-release-gate',
  hooks: {
    'astro:build:done': ({ dir }) => {
      const f = new URL('janghan/data/v2/items.json', dir);
      const d = JSON.parse(readFileSync(f, 'utf8'));
      d.jh02 = process.env.JH_STAGING === '1'
        ? JSON.parse(readFileSync(new URL('./src/data/jh/private/items-jh02.json', import.meta.url), 'utf8'))
        : (d.jh02 ?? []).map(({ id, kind, title, start, end }) => ({ id, kind, title, start, end }));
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
