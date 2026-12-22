// 長恨 1927 — data access and the one renderer for transcription markup.
import raw from '../data/jh/items.json';

export interface Block { scan: number; printed: string | null; kind: string; tier: string; lines: string[] }
export interface Item {
  id: string; kind: string; subkind?: string; title: string; byline: string | null; captions: string[];
  start: number; end: number; tier: string; blocks: Block[]; chars: number; uncertain: number; illegible: number; withheld?: boolean;
  w2_no?: number | null; facsimile?: boolean; pending?: string[];
}

/** No inner-page image is published (decision D07). Flip only with a holder's written consent. */
export const SHOW_SCANS = false;

export const items = (raw as Record<string, Item[]>).jh01;
/** Release gate (decisions D21, D27, D28). Issue 2 survives only in the 2009 re-typeset edition. While flag jh02 of
 *  ../장한/research/13_permission_pending.csv reads PUBLISH WITH NOTICE, build_edition.py writes its text into the
 *  tracked data and every build shows it with the permission notice (D28). Under WITHHOLD the tracked data keeps
 *  catalogue fields only, the text goes to git-ignored src/data/jh/private/, and only JH_STAGING=1 reads it (D27). */
export const STAGING = process.env.JH_STAGING === '1';
const tracked2 = (raw as Record<string, Item[]>).jh02 ?? [];
const PUBLIC2 = tracked2.some((i) => Array.isArray(i.blocks));
const priv = import.meta.glob('../data/jh/private/*.json', { eager: true, import: 'default' }) as Record<string, unknown>;
const P = <T>(name: string) => (PUBLIC2 ? undefined : (priv[`../data/jh/private/${name}.json`] as T | undefined));
if (STAGING && !PUBLIC2 && !P('items-jh02')) throw new Error('JH_STAGING=1 needs src/data/jh/private/: run ../장한/scripts/build_edition.py --site');
export const SHOW_ISSUE2_TEXT = PUBLIC2 || STAGING;
export const items2: Item[] = PUBLIC2 ? tracked2 : STAGING ? P<Item[]>('items-jh02')! : [];
export const issueOf = (i: Item) => (i.id.startsWith('jh02') ? 2 : 1);
export const byId = new Map([...items, ...items2].map((i) => [i.id, i]));
export const slug = (id: string) => id.replace('.', '-');

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/** Transcription markup → HTML. [?字] uncertain, □ illegible, {W2: …} 2009 variant, {gloss: …} printed reading. */
export function mark(line: string): string {
  return esc(line)
    .replace(/\{W2:\s*([^}]*)\}/g, '<span class="jh-var" title="The 2009 edition reads otherwise"> 2009: $1</span>')
    .replace(/\{gloss:\s*([^}]*)\}/g, '<span class="jh-gloss">$1</span>')
    .replace(/\[\?([^\]]*)\]/g, '<span class="jh-unc" title="Uncertain reading">$1</span>')
    .replace(/(□+…?)/g, '<span class="jh-gap" title="Illegible in the scan">$1</span>');
}

/** Plain text for titles, search and meta descriptions: markup removed, readings kept. */
export const plain = (s: string) =>
  s.replace(/\{[^}]*\}/g, '').replace(/\[\?([^\]]*)\]/g, '$1').replace(/\s+/g, ' ').trim();

export const pagesOf = (i: Item) => {
  const p = i.blocks.map((b) => b.printed).filter(Boolean) as string[];
  if (!p.length) return issueOf(i) === 2 ? 'unnumbered' : `scan ${i.start}${i.end > i.start ? `–${i.end}` : ''}`;
  if (issueOf(i) === 2) return p[0] === p[p.length - 1] ? `2009 ed. p. ${p[0]}` : `2009 ed. pp. ${p[0]}–${p[p.length - 1]}`;
  return p[0] === p[p.length - 1] ? `p. ${p[0]}` : `pp. ${p[0]}–${p[p.length - 1]}`;
};

const KIND: Record<string, string> = {
  cover: 'Cover', toc: 'Contents page', item: 'Text', supplement: 'Advertising supplement',
  ad: 'Advertisement', notice: 'Notice', colophon: 'Price list and colophon',
};
export const kindLabel = (i: Item) => (i.kind === 'paratext' ? KIND[i.subkind ?? 'ad'] : KIND[i.kind]) ?? i.kind;

// ---- research data (written by ../장한/scripts/build_edition.py --site) ----
import peopleRaw from '../data/jh/people.json';
import receptionRaw from '../data/jh/reception.json';
import gazetteerRaw from '../data/jh/gazetteer.json';

export interface Source { id?: string; citation: string; url?: string; accessed?: string; access_level?: string; excerpt?: string }
export interface Person {
  id: string; name_hanja: string | null; name_hangul: string | null; name_mr: string | null; role_in_janghan: string;
  byline_forms: string[]; identification_grade: string; born: string | null; died: string | null; real_name: string | null;
  affiliations: { org: string; period: string; source_id: string }[]; facts: { claim: string; source_id: string; excerpt: string }[];
  relations: { to: string; type: string; basis: string; source_id: string }[]; sources: Source[]; items: string[];
}
export interface Notice { id: string; category: string; source: string; date: string; page: string; headline_orig: string; excerpt_orig: string; english_gloss: string; url: string; accessed: string; access_level: string; notes: string }
export interface Place { id: string; name_hanja: string; name_hangul: string; name_mr: string; type: string; period_address: string; modern_address: string; lat: number | null; lng: number | null; confidence: string; active_from: string; active_to: string; janghan_role: string; notes: string; sources: Source[] }

export const people = peopleRaw as unknown as Person[];
export const personById = new Map(people.map((p) => [p.id, p]));
if (!SHOW_ISSUE2_TEXT) people.forEach((p) => (p.items = p.items.filter((i) => !i.startsWith('jh02'))));
export const personOfItem = new Map(people.flatMap((p) => p.items.map((i) => [i, p] as const)));
export const reception = (receptionRaw as unknown as Notice[]).slice().sort((a, b) => a.date.localeCompare(b.date));
export const places = gazetteerRaw as unknown as Place[];

/** D08, D23: the export blanks the text of an item printed under the name of someone who probably died after 1962,
 *  unless D28's register publishes it with a notice. */
export const WITHHELD = new Set([...items, ...items2].filter((i) => i.withheld).map((i) => i.id));

// ---- texts published while copyright permission is sought (D28; written by build_edition.py) ----
import pendingRaw from '../data/jh/pending.json';
export interface Pending { key: string; flag: string; what: string; permission_from: string; credit: string; since: string; decision: string; items: string[] }
export const PENDING = (pendingRaw as Pending[]).filter((r) => r.flag === 'PUBLISH WITH NOTICE');
const pendingByKey = new Map(PENDING.map((r) => [r.key, r]));
/** Splits mixed English–Korean text so only its Hangul/hanja runs get lang="ko" (a run may hold spaces, digits and
 *  punctuation, but starts and ends on a Korean or CJK character or bracket). */
const KO_CH = '\u1100-\u11FF\u3130-\u318F\uAC00-\uD7AF\u3400-\u9FFF\uF900-\uFAFF';
const KO_RUN = new RegExp(`[${KO_CH}「『《〈][${KO_CH}「」『』《》〈〉·:,\\s\\d]*[${KO_CH}」』》〉]|[${KO_CH}]`, 'g');
export const koRuns = (s: string): [string, boolean][] => {
  const out: [string, boolean][] = []; let at = 0;
  for (const m of s.matchAll(KO_RUN)) { if (m.index! > at) out.push([s.slice(at, m.index), false]); out.push([m[0], true]); at = m.index! + m[0].length; }
  if (at < s.length) out.push([s.slice(at), false]);
  return out;
};
export const pendingOf = (i: Item) => (i.pending ?? []).map((k) => pendingByKey.get(k)).filter(Boolean) as Pending[];

export const GRADE: Record<string, string> = {
  DOCUMENTED: 'Documented: a source ties this person to the magazine',
  PROBABLE: 'Probable: name, guild and date fit; no source makes the tie',
  POSSIBLE: 'Possible: a name match only',
  UNIDENTIFIED: 'Unidentified',
};
export const personName = (p: Person) => p.name_hanja || p.name_hangul || p.name_mr || p.id;

// ---- modern Korean and English versions, aligned to blocks (written by build_edition.py) ----
import versionsRaw from '../data/jh/versions.json';
/** blocks: block index → lines, one per line of the 1927 block. */
export interface Version { title_en?: string; blocks: Record<string, { ko?: string[]; en?: string[] }> }
export const versions = { ...versionsRaw, ...(SHOW_ISSUE2_TEXT ? P<object>('versions-jh02') : {}) } as unknown as Record<string, Version>;

// ---- reading state per page (the register of doubt); issue 2's notes quote its text, so they are private ----
import proofRaw from '../data/jh/proof.json';
export interface ProofPage { issue: string; scan: number; printed: string | null; second: boolean; proof: string; confidence: string; changes: number | null; checks: string[]; uncertain: number; illegible: number }
const proof2 = SHOW_ISSUE2_TEXT ? P<ProofPage[]>('proof-jh02') ?? [] : [];
export const proof = (proofRaw as ProofPage[]).map((p) => (p.issue === 'jh02' ? proof2.find((q) => q.scan === p.scan) ?? p : p));
