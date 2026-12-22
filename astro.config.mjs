import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { readFileSync, writeFileSync } from 'node:fs';

// 長恨 1927 release gate (decisions D21, D27, D28). Issue 2 is the 2009 edition's re-typeset text. While flag jh02
// of ../장한/research/13_permission_pending.csv reads PUBLISH WITH NOTICE, build_edition.py tags each issue-2 record
// `pending: ["jh02"]` and the public download keeps it; any issue-2 record without that tag is cut back to catalogue
// fields here (a backstop). Under WITHHOLD, a staging build (JH_STAGING=1) puts the private text back in.
const janghanGate = {
  name: 'janghan-release-gate',
  hooks: {
    'astro:build:done': ({ dir }) => {
      const f = new URL('janghan/data/v2/items.json', dir);
      const d = JSON.parse(readFileSync(f, 'utf8'));
      const cat = ({ id, kind, title, start, end }) => ({ id, kind, title, start, end });
      const pub = (d.jh02 ?? []).filter((i) => i.blocks && (i.pending ?? []).includes('jh02'));
      d.jh02 = pub.length
        ? (d.jh02 ?? []).map((i) => ((i.pending ?? []).includes('jh02') ? i : cat(i)))
        : process.env.JH_STAGING === '1'
          ? JSON.parse(readFileSync(new URL('./src/data/jh/private/items-jh02.json', import.meta.url), 'utf8'))
          : (d.jh02 ?? []).map(cat);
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
