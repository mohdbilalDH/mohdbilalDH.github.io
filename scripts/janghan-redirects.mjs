// Leaves a meta-refresh stub at every URL of the retired 2026-08 edition (GitHub Pages has no
// server redirects). Run once after changing the map: `node scripts/janghan-redirects.mjs`.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const target = (u) =>
  u.includes('/contributor') ? '/janghan/people/'
  : u.includes('/place') ? '/janghan/places/'
  : /witnesses|methods|architecture/.test(u) ? '/janghan/method/'
  : '/janghan/read/';

let n = 0;
for (const u of readFileSync(new URL('./janghan-old-urls.txt', import.meta.url), 'utf8').split('\n').filter(Boolean)) {
  if (u === '/janghan/index.html') continue; // the new overview lives there
  const to = target(u), file = fileURLToPath(new URL('../public', import.meta.url)) + u.normalize('NFC');
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex"><link rel="canonical" href="https://mohdbilaldh.github.io${to}"><meta http-equiv="refresh" content="0;url=${to}"></head><body><p>This page of the 2026 edition has moved to <a href="${to}">${to}</a>.</p></body></html>\n`);
  n++;
}
console.log(n, 'redirect stubs written');
