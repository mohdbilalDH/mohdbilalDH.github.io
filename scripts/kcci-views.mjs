// Derive the KCCI heritage page's data from the published Zenodo deposit v1.1 (KCCI_DEP, default: its folder):
// counts, the hero figure, the human–AI α tables, the hypothesis verdicts and the findings' reliability
// marks. Findings and links are hand-authored in src/data/kcci-findings.json. Every number comes from a
// file in the published v1.1 deposit. Idempotent: `npm run kcci:views`. KCCI_TEST_DOI sets links.article_doi (tests only);
// KCCI_OUT redirects the JSON so a test never overwrites src/data/kcci.json.
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from 'node:fs';

const DEP = process.env.KCCI_DEP || '../../KCCI_Heritage_Paper/07_zenodo/v1.1/kcci_programme_corpus_2012-2026';
const OUT = process.env.KCCI_OUT || 'src/data/kcci.json';
const PUB = 'public/data/kcci-heritage';
const read = (f) => readFileSync(`${DEP}/${f}`, 'utf8');

// RFC 4180 rows: quoted fields may hold commas, doubled quotes and newlines
function csv(f) {
  const rows = [[]]; let cell = '', q = false; const s = read(f);
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (q) { if (ch === '"' && s[i + 1] === '"') { cell += '"'; i++; } else if (ch === '"') q = false; else cell += ch; }
    else if (ch === '"') q = true;
    else if (ch === ',') { rows.at(-1).push(cell); cell = ''; }
    else if (ch === '\n') { rows.at(-1).push(cell.replace(/\r$/, '')); cell = ''; rows.push([]); }
    else cell += ch;
  }
  if (cell || rows.at(-1).length) rows.at(-1).push(cell); else rows.pop();
  const [head, ...body] = rows;
  return body.map((r) => Object.fromEntries(head.map((h, j) => [h, r[j]])));
}

// --- counts ---
const posts = csv('data/posts_metadata.csv');
const recovery = csv('data/wayback/recovery_log.csv');
const counts = {
  versions: posts.length,
  versions_en: posts.filter((p) => p.lang === 'en').length,
  versions_ko: posts.filter((p) => p.lang === 'ko').length,
  posts: new Set(posts.map((p) => p.seq)).size,
  editions: csv('data/programme_codes.csv').length,
  archived_missing: recovery.length,
  archived_recovered: recovery.filter((r) => r.recovered === 'True').length,
  collected: posts.map((p) => p.accessed_utc.slice(0, 10)).sort().at(-1),
};
if (counts.archived_recovered !== new Set(csv('data/wayback/wayback_document_codes.csv').map((r) => r.seq)).size) throw new Error('recovered posts: recovery_log and wayback_document_codes disagree');

// --- hero figure ---
const PERIODS = ['2012–19', '2020–21', '2022–26'];
const figRows = csv('results/figures/source_data/fig1_source.csv');
const figure = figRows.map((r) => Object.fromEntries([['domain', r.domain], ...PERIODS.map((p) => [p, Number(r[p])])]));
// n_note ("heritage 255/93/176; Hallyu 254/94/179; ...") holds the per-period denominators; same on every row
if (new Set(figRows.map((r) => r.n_note)).size !== 1) throw new Error('fig1_source.csv: n_note differs between rows');
const figure_n = Object.fromEntries(figRows[0].n_note.split(';').map((g) => {
  const [, name, ns] = g.trim().match(/^(.+) (\d+\/\d+\/\d+)$/);
  return [name, Object.fromEntries(ns.split('/').map((n, i) => [PERIODS[i], +n]))];
}));

// --- α tables: the "Both languages" table of each RESULTS file ---
function alpha(f) {
  const text = read(f), n = +text.match(/### Both languages \(n = (\d+)\)/)[1];
  const sec = text.split('### Both languages')[1].split('###')[0];
  const out = {};
  for (const m of sec.matchAll(/^\| (\w+)(?: \(set\))? \| (-?[\d.]+) \| (-?[\d.]+)–(-?[\d.]+) \| (\d+) \/ (\d+) \|$/gm)) {
    out[m[1]] = { a: +m[2], lo: +m[3], hi: +m[4], n, n_pos_human: +m[5], n_pos_ai: +m[6] };
  }
  if (!out.heritage_element) throw new Error(`no α table parsed from ${f}`);
  return out;
}
const V3A = alpha('validation/V3/V3A/RESULTS.md');
const V3B = alpha('validation/V3/V3B/RESULTS.md');
const alphas = { V3A, V3B, V3A_aliased: { heritage_element: alpha('validation/V3/V3A/RESULTS_with_aliases.md').heritage_element },
  V3B_aliased: { heritage_element: alpha('validation/V3/V3B/RESULTS_with_aliases.md').heritage_element } };

// --- hypotheses: the frozen main tests only, not the sensitivity checks ---
const main = read('results/RESULTS_H1-H5.md').split('## Main tests')[1].split('## Sensitivity')[0];
const hypotheses = main.split(/^### /m).slice(1).map((s) => ({ id: s.slice(0, 2), verdict: s.match(/\*\*Verdict: (.+?)\*\*/)[1] }));

// --- claims: each finding is split into claims, and each claim carries its own mark, computed here.
// mark = threshold class of the lowest V3A (random-sample) α among the claim's variables, capped at
// tentative when supplement_flag is set (any variable with V3B α < 0.667; a variable absent from V3B does
// not set it). A claim with no checked variable is 'unchecked': the page says so instead of showing an α.
// Every evidence item names a deposit file and a line fragment; the build fails if the fragment is not in
// the file or does not hold the numbers the item states (n, d, pct), so no number is typed unverified.
const fmt = (x) => x.toFixed(2);
const thresholds = { reliable: 0.80, tentative: 0.667 }; // Krippendorff's conventional cut-offs, applied by this page; the article states none
const mark = (x) => (x >= thresholds.reliable ? 'reliable' : x >= thresholds.tentative ? 'tentative' : 'caution');
const src = JSON.parse(readFileSync('src/data/kcci-findings.json', 'utf8'));
const cache = {};
const has = (line, v) => new RegExp(`(?<![\\d.])${v.replace('.', '\\.')}(?!\\d|\\.\\d)`).test(line);
function verify(id, items = []) {
  for (const e of items) {
    const text = (cache[e.file] ??= read(e.file));
    if (!text.includes(e.match)) throw new Error(`${id}: "${e.match}" not found in ${e.file}`);
    for (const k of ['n', 'd', 'pct']) if (e[k] !== undefined && !has(e.match, e[k])) throw new Error(`${id}: ${k}=${e[k]} not in "${e.match}"`);
  }
}
const findings = src.findings.map((f) => ({ ...f, claims: f.claims.map((c) => {
  verify(c.id, c.evidence); verify(c.id, c.sensitivity_evidence);
  if (!c.variables.length) {
    if (!c.unvalidated) throw new Error(`${c.id}: no checked variable and no unvalidated note`);
    return { ...c, mark: 'unchecked', supplement_flag: false };
  }
  for (const v of c.variables) if (!V3A[v]) throw new Error(`${c.id}: ${v} is not in the V3A α table`);
  const low = Math.min(...c.variables.map((v) => V3A[v].a));
  const sup = c.variables.filter((v) => V3B[v]).map((v) => V3B[v].a);
  const supLow = sup.length ? Math.min(...sup) : null;
  const flag = supLow !== null && supLow < thresholds.tentative;
  const m = mark(low);
  return { ...c, alpha: low, mark: flag && m === 'reliable' ? 'tentative' : m, supplement_flag: flag, ...(flag && { supplement_alpha: supLow }) };
}) }));
const propositions = src.propositions.map((p) => {
  const h = hypotheses.find((x) => x.id === p.id);
  // the article's verdict wording must agree with the deposit's frozen verdict
  if (!h || p.verdict.startsWith('Supported') !== h.verdict.startsWith('SUPPORTED')) throw new Error(`${p.id}: article and deposit verdicts disagree`);
  return { ...p, deposit_verdict: h.verdict };
});

// --- figures 2 and 3 of the article, from their deposited source data ---
const fig2 = csv('results/figures/source_data/fig2_source.csv').map((r) => ({ panel: r.panel, category: r.category, n: r.n,
  ...Object.fromEntries(PERIODS.map((p) => [p, Number(r[p])])) }));
const fig3 = csv('results/figures/source_data/fig3_source.csv');
const REL = ['no Hallyu', 'other role', 'co-located', 'bridged', 'umbrella'];
// panel a rows hold five counts under a three-period header, so they are read as raw lines
const fig3a = read('results/figures/source_data/fig3_source.csv').split(/\r?\n/).filter((l) => l.startsWith('a,')).map((l) => {
  const [, period, ...rest] = l.split(',');
  if (rest.length !== 6 || rest[5] !== 'counts in order: no Hallyu / other role / co-located / bridged / umbrella') throw new Error('fig3_source: unexpected panel a layout');
  return { period, ...Object.fromEntries(REL.map((k, i) => [k, Number(rest[i])])) };
});
const fig3b = fig3.filter((r) => r.panel === 'b').map((r) => ({ rule: r.row, ...Object.fromEntries(PERIODS.map((p) => [p, Number(r[p])])) }));
const relN = { '2012–19': 75, '2020–21': 17, '2022–26': 69 };
for (const r of fig3a) if (REL.reduce((a, k) => a + r[k], 0) !== relN[r.period]) throw new Error(`fig3a ${r.period}: relations do not sum to the heritage editions`);

// --- the year timeline: editions per year (results table), editions of unknown content (RQ1), missing posts ---
const unknown = Object.fromEntries([...read('results/RESULTS_RQ1.md').split('## Editions per year')[1].matchAll(/^\| (\d{4}) \| (\d+) \| (\d+) \|$/gm)].map((m) => [m[1], { editions: +m[2], unknown: +m[3] }]));
const years = csv('results/tables/editions_by_year.csv').map((r) => {
  const u = unknown[r.year];
  if (!u || u.editions !== +r.editions) throw new Error(`timeline ${r.year}: editions_by_year and RESULTS_RQ1 disagree`);
  return { year: +r.year, editions: +r.editions, unknown: u.unknown, heritage: +r.heritage };
});
// the yearly heritage counts must add up to the H1 period counts, or the timeline would contradict the findings
for (const [p, from, to, n] of [['2012–19', 2012, 2019, 75], ['2020–21', 2020, 2021, 17], ['2022–26', 2022, 2026, 69]])
  if (years.filter((y) => y.year >= from && y.year <= to).reduce((a, y) => a + y.heritage, 0) !== n) throw new Error(`timeline: heritage years do not add up to ${n} in ${p}`);
const missing = Object.fromEntries(read('data/wayback/missing_posts_by_period.txt').match(/^total +(\d+) +(\d+) +(\d+) +(\d+)$/m).slice(1, 4).map((v, i) => [PERIODS[i], +v]));
const timeline = { years, missing_posts: missing, partial_year: 2026 };

const links = Object.fromEntries(Object.entries(src.links).filter(([, v]) => v));
if (process.env.KCCI_TEST_DOI) links.article_doi = process.env.KCCI_TEST_DOI;

// --- public copies and the JSON, keys sorted ---
// also re-copied on test runs (KCCI_OUT); harmless, the copy is byte-identical to DEP
mkdirSync(PUB, { recursive: true });
for (const f of ['results/figures/source_data/fig1_source.csv', 'results/figures/source_data/fig2_source.csv', 'results/figures/source_data/fig3_source.csv', 'results/tables/editions_by_year.csv'])
  copyFileSync(`${DEP}/${f}`, `${PUB}/${f.split('/').at(-1)}`);
const sortKeys = (x) => (Array.isArray(x) ? x.map(sortKeys)
  : x && typeof x === 'object' ? Object.fromEntries(Object.keys(x).sort().map((k) => [k, sortKeys(x[k])])) : x);
writeFileSync(OUT, JSON.stringify(sortKeys({ counts, figure, figure_n, fig2, fig3a, fig3b, timeline, alpha: alphas, hypotheses, propositions, findings, links, thresholds, draft: src.draft, summary: src.summary, references: src.references, source_text: src.source_text }), null, 2) + '\n');
console.log(`kcci: ${counts.versions} versions, ${findings.length} findings, ${findings.flatMap((f) => f.claims).length} claims → ${OUT}`);
