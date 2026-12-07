// Derive the KCCI heritage page's data from the Zenodo deposit (KCCI_DEP, default: the workspace copy):
// counts, the hero figure, the human–AI α tables, the hypothesis verdicts and the findings' reliability
// marks. Findings and links are hand-authored in src/data/kcci-findings.json. Every number comes from a
// deposit file. Idempotent: `npm run kcci:views`. KCCI_TEST_DOI sets links.article_doi (tests only);
// KCCI_OUT redirects the JSON so a test never overwrites src/data/kcci.json.
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from 'node:fs';

const DEP = process.env.KCCI_DEP || '../DH-3 KCCI Heritage Programme/deposit/kcci_programme_corpus_2012-2026';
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
if (counts.archived_recovered !== csv('data/wayback/posts_wayback_metadata.csv').length) throw new Error('recovered posts: recovery_log and posts_wayback_metadata disagree');

// --- hero figure ---
const PERIODS = ['2012–19', '2020–21', '2022–26'];
const figure = csv('results/figures/source_data/fig1_source.csv')
  .map((r) => Object.fromEntries([['domain', r.domain], ...PERIODS.map((p) => [p, Number(r[p])])]));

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

// --- findings: mark = lowest α of the finding's variables across V3A and V3B ---
const fmt = (x) => x.toFixed(2);
const mark = (x) => (x >= 0.80 ? 'reliable' : x >= 0.667 ? 'tentative' : 'caution');
const src = JSON.parse(readFileSync('src/data/kcci-findings.json', 'utf8'));
const findings = src.findings.map((f) => {
  const parts = f.variables.map((v) => {
    if (!V3A[v]) throw new Error(`${f.id}: ${v} is not in the V3A α table`);
    return V3B[v] ? `${v}: random sample ${fmt(V3A[v].a)}, supplement ${fmt(V3B[v].a)}` : `${v}: random sample ${fmt(V3A[v].a)} (not in the supplement)`;
  });
  const vals = f.variables.flatMap((v) => [V3A[v].a, ...(V3B[v] ? [V3B[v].a] : [])]);
  const low = Math.min(...vals);
  const merged = f.variables.filter((v) => alphas.V3A_aliased[v])
    .map((v) => ` With spelling variants merged (judged by the first author, not blind), ${v}: random sample ${fmt(alphas.V3A_aliased[v].a)}, supplement ${fmt(alphas.V3B_aliased[v].a)}; the mark uses the names as written.`);
  return { ...f, mark: mark(low), detail: `Lowest α ${fmt(low)}. ${parts.join('; ')}.${merged.join('')}` };
});

const links = Object.fromEntries(Object.entries(src.links).filter(([, v]) => v));
if (process.env.KCCI_TEST_DOI) links.article_doi = process.env.KCCI_TEST_DOI;

// --- public copies and the JSON, keys sorted ---
mkdirSync(PUB, { recursive: true });
copyFileSync(`${DEP}/results/figures/source_data/fig1_source.csv`, `${PUB}/fig1_source.csv`);
copyFileSync(`${DEP}/results/CLAIMS_LEDGER.csv`, `${PUB}/CLAIMS_LEDGER.csv`);
const sortKeys = (x) => (Array.isArray(x) ? x.map(sortKeys)
  : x && typeof x === 'object' ? Object.fromEntries(Object.keys(x).sort().map((k) => [k, sortKeys(x[k])])) : x);
writeFileSync(OUT, JSON.stringify(sortKeys({ counts, figure, alpha: alphas, hypotheses, findings, links }), null, 2) + '\n');
console.log(`kcci: ${counts.versions} versions, ${findings.length} findings → ${OUT}`);
