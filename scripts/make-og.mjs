// Render the share cards (1200×630) from the site's own tokens, fonts and data with headless Chrome:
// public/og.png (the default card) and public/og/<slug>.png (one for each project in src/data/projects.ts).
// Every word on a card is read from src/data/site.ts or src/data/projects.ts; none is typed here, and a card
// carries no drawn control. What each card says is written to src/data/og.json (its lines, its alt text, its
// size and SHA-256, and for a project card the address of the project): Base.astro reads that file for
// og:image and og:image:alt, and tests/e2e/test_head.py checks every line against the pages. After a change
// to a project's title, kind or dates, or to the name, role or affiliation in site.ts, run this again:
// npm run og
// Serves the project root on 127.0.0.1 so the fontsource files in node_modules resolve, then screenshots
// one inline page for each card. Nothing is requested from outside this machine.
import { execFileSync, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { resolve, join, extname } from 'node:path';
import { build } from 'esbuild'; // installed with Astro (Vite runs on it): no new dependency

// The headless shell that Playwright installed for the tests comes first: it takes a shot in a few seconds.
// Desktop Chrome also works, but version 159 waits about 30 seconds before it exits and leaves a helper
// process behind (both are dealt with below).
function testBrowser() {
  const cache = process.env.PLAYWRIGHT_BROWSERS_PATH
    ?? join(homedir(), process.platform === 'darwin' ? 'Library/Caches/ms-playwright' : '.cache/ms-playwright');
  if (!existsSync(cache)) return [];
  const build = (d) => Number(d.split('-').pop());
  return readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell-'))
    .sort((a, b) => build(b) - build(a))
    .flatMap((d) => readdirSync(join(cache, d)).map((sub) => join(cache, d, sub, 'chrome-headless-shell')));
}
const chrome = [
  ...testBrowser(),
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium-browser',
].find(existsSync);
if (!chrome) throw new Error('No headless Chrome found');

const W = 1200, H = 630, MAX_BYTES = 300 * 1024;

// The data files are TypeScript and import JSON, so they are bundled in memory and imported from there.
const bundle = await build({
  stdin: {
    contents: "export { site } from './src/data/site.ts'; export { projects, kindLabel } from './src/data/projects.ts';",
    resolveDir: resolve('.'), loader: 'ts',
  },
  bundle: true, format: 'esm', write: false, logLevel: 'silent',
});
const { site, projects, kindLabel } = await import(
  `data:text/javascript;base64,${Buffer.from(bundle.outputFiles[0].text).toString('base64')}`);

const host = new URL(site.url).host;
const mark = site.role.split(' · ');                                         // the header lockup's two lines
const strapline = site.title.slice(site.name.length).replace(/^\s*·\s*/, ''); // site.title without the name

// One entry for each card: where it is written, the lines printed on it, and the same words as its alt text.
const cards = [
  {
    key: 'default', file: 'public/og.png', image: '/og.png',
    lines: [site.name, strapline, host, site.affiliationShort],
    alt: `${site.name}. ${strapline}. ${site.affiliationShort}.`,
    body: `<div class="top"><span class="host">${esc(host)}</span></div>
<div class="mid"><h1 class="${size(site.name)}">${han(site.name)}</h1><p class="lede">${han(strapline)}</p><span class="bar"></span></div>`,
  },
  ...projects.map((p) => ({
    key: p.slug, file: `public/og/${p.slug}.png`, image: `/og/${p.slug}.png`, href: p.href,
    lines: [p.title, kindLabel[p.kind], p.dates, site.name, ...mark, host, site.affiliationShort],
    alt: `${p.title}. ${kindLabel[p.kind]}, ${p.dates}. ${site.name}, ${site.affiliationShort}.`,
    body: `<div class="top"><span class="lockup"><span class="name">${han(site.name)}</span><span class="rule"></span><span class="mark">${mark.map(esc).join('<br>')}</span></span><span class="host">${esc(host)}</span></div>
<div class="mid"><p class="kind">${esc(kindLabel[p.kind])} · ${esc(p.dates)}</p><h1 class="${size(p.title)}">${han(p.title)}</h1><span class="bar"></span></div>`,
  })),
];
for (const c of cards) {
  const dash = c.lines.find((l) => l.includes('\u2014'));
  if (dash) throw new Error(`${c.key}: an em dash in "${dash}" (DESIGN.md row 56)`);
}

function esc(t) { return t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
// Hanja and hangul are marked as Korean, as on the project cards, so they are set in the Korean serif face.
function han(t) { return esc(t).replace(/[\u3400-\u9fff\uac00-\ud7af]+/g, '<span lang="ko">$&</span>'); }
// The title steps down with its length so that the longest one (the KCC India article) still fits.
function size(t) { return t.length <= 16 ? 't-xl' : t.length <= 48 ? 't-l' : t.length <= 80 ? 't-m' : 't-s'; }

const tokens = readFileSync('src/styles/tokens.css', 'utf8');
const page = (c) => `<!doctype html><html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="/node_modules/@fontsource-variable/playfair-display/index.css">
<link rel="stylesheet" href="/node_modules/@fontsource-variable/mulish/index.css">
<link rel="stylesheet" href="/node_modules/@fontsource-variable/open-sans/index.css">
<link rel="stylesheet" href="/node_modules/@fontsource/noto-serif-kr/700.css">
<style>${tokens}
html,body{margin:0;width:${W}px;height:${H}px;background:var(--ground);color:var(--text);font-family:var(--f-body)}
.card{box-sizing:border-box;width:${W}px;height:${H}px;padding:0 88px 60px;display:flex;flex-direction:column;justify-content:space-between;border-top:14px solid var(--navy)}
.top{display:flex;justify-content:space-between;align-items:center;min-height:44px;padding-top:40px;color:var(--navy)}
.lockup{display:flex;align-items:center;gap:18px}
.name{font:600 26px/1 var(--f-title)}
.rule{width:1px;height:44px;background:var(--navy);opacity:.5}
.mark,.host,.kind,.bottom{font:400 15px/1.3 var(--f-ui);letter-spacing:.2em;text-transform:uppercase}
.kind{font-size:20px;letter-spacing:.14em;color:var(--navy);margin:0 0 18px}
h1{font:600 76px/1.12 var(--f-title);color:var(--title);margin:0;text-wrap:balance}
h1.t-xl{font-size:132px;line-height:1}
h1.t-m{font-size:62px}
h1.t-s{font-size:52px;line-height:1.16}
.lede{font:400 38px/1.3 var(--f-ui);color:var(--text);margin:22px 0 0}
.bar{display:block;width:96px;height:6px;margin-top:34px;background:var(--yellow)}
.bottom{font-size:16px;letter-spacing:.14em;color:var(--muted)}
</style></head><body><div class="card">
${c.body}
<div class="bottom">${esc(site.affiliationShort)}</div>
</div></body></html>`;

const MIME = { '.css': 'text/css', '.woff2': 'font/woff2', '.woff': 'font/woff', '.html': 'text/html' };
const server = createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const card = cards.find((c) => p === `/og/${c.key}.html`);
  if (card) { res.writeHead(200, { 'content-type': 'text/html' }); return res.end(page(card)); }
  try {
    const body = readFileSync(join(resolve('.'), p));
    res.writeHead(200, { 'content-type': MIME[extname(p)] ?? 'application/octet-stream' });
    res.end(body);
  } catch { res.writeHead(404).end(); }
});

// Its own empty profile: the run neither reads nor writes the profile of a Chrome that is open, and
// Chrome is told to make no background request of its own. A shot is finished when its file is whole, not
// when the browser exits: on a busy machine the browser can write the file and then wait without end, and
// it does not answer a polite stop in that state, so it is stopped outright. A shot with no file after
// 60 seconds is tried again, three times in all.
const profile = mkdtempSync(join(tmpdir(), 'make-og-'));
const whole = (file) => {  // a PNG that ends with its IEND chunk
  try { return readFileSync(file).subarray(-8, -4).toString('latin1') === 'IEND'; } catch { return false; }
};
const shot = (url, out, tries = 3) => new Promise((done, fail) => {
  rmSync(out, { force: true });
  const child = spawn(chrome, [
    '--headless', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
    `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--disable-extensions',
    '--disable-background-networking', '--disable-component-update', '--disable-sync',
    `--window-size=${W},${H}`, `--screenshot=${out}`, '--virtual-time-budget=4000', url,
  ], { stdio: 'ignore', detached: true });
  let over = false;
  const finish = (err) => {
    if (over) return;
    over = true;
    clearInterval(watch);
    clearTimeout(guard);
    for (const pid of [-child.pid, child.pid]) { try { process.kill(pid, 'SIGKILL'); } catch { /* already gone */ } }
    if (!err) done();
    else if (tries > 1) shot(url, out, tries - 1).then(done, fail);
    else fail(err);
  };
  const watch = setInterval(() => { if (whole(out)) finish(); }, 250);
  const guard = setTimeout(() => finish(new Error(`${chrome} wrote no screenshot of ${url} in 60 seconds`)), 60_000);
  child.on('error', finish);
  child.on('exit', (code) => finish(whole(out) ? undefined : new Error(`${chrome} wrote no screenshot of ${url} (exit ${code})`)));
});
// Whatever the browser left running is found by the profile folder in its command line, which only this run uses.
const sweep = () => {
  try {
    for (const pid of execFileSync('pgrep', ['-f', profile], { encoding: 'utf8' }).split('\n').filter(Boolean)) {
      try { process.kill(Number(pid), 'SIGKILL'); } catch { /* already gone */ }
    }
  } catch { /* pgrep found nothing */ }
};

server.listen(0, '127.0.0.1', async () => {
  const { port } = server.address();
  const record = {};
  try {
    mkdirSync(resolve('public/og'), { recursive: true });
    for (const c of cards) {
      const out = resolve(c.file);
      await shot(`http://127.0.0.1:${port}/og/${c.key}.html`, out);
      const png = readFileSync(out);
      const [w, h] = [png.readUInt32BE(16), png.readUInt32BE(20)];
      if (w !== W || h !== H) throw new Error(`${c.file} is ${w}×${h}, not ${W}×${H}`);
      if (png.length > MAX_BYTES) throw new Error(`${c.file} is ${png.length} bytes, over ${MAX_BYTES}`);
      record[c.key] = { image: c.image, ...(c.href && { href: c.href }), width: w, height: h, alt: c.alt, lines: c.lines,
        bytes: png.length, sha256: createHash('sha256').update(png).digest('hex') };
      console.log(`wrote ${c.file} (${png.length} bytes)`);
    }
    writeFileSync(resolve('src/data/og.json'), `${JSON.stringify(record, null, 2)}\n`);
    console.log('wrote src/data/og.json');
  } catch (err) {
    console.error(err);
    process.exitCode = 1;
  } finally {
    server.close();
    sweep();
    rmSync(profile, { recursive: true, force: true });
  }
});
