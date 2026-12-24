// The Buddhist Bridges timeline instrument as one pure function: the data file and a view state go
// in, markup comes out. The explore page calls it when the site is built (the default view, so the
// chart reads without JavaScript) and again in the browser for every preset, zoom, filter and
// width, so the two drawings cannot drift apart.
//
// The drawing is laid out in real pixels: the viewBox is as wide as the plot, so a label set at
// 13 is 13px on screen at every width. Labels are measured with the advance widths below, wrapped
// rather than cut, and packed so that no two marks share ground.
//
// Every value comes from timeline.json. Nothing here types a year, a count or a grade.

export interface TLMark {
  id: string; lane: string; kind: string; start: number; end: number; precision: string; label: string;
  sub: string; confidence: string; status: string; legendary: boolean; band: string; scope: string;
  single_source: boolean; source_count: number; ticks?: { year: number; kind: string; ref: string }[];
}
export interface TLBand { id: string; label: string; start: number; end: number }
export interface TLData {
  meta: { axis: { start: number; end: number }; gaps: { start: number; end: number; label: string }[] };
  bands: TLBand[]; marks: TLMark[]; lane_order: string[];
  ribbons: { record_density: Record<string, number>; basis: string };
}
export interface TLState {
  lanes: Set<string>; domain: number[]; corrob: boolean; context: boolean; legendary: boolean; preset: string;
}
export interface TLOut { svg: string; rows: string; count: string; summary: string; shown: number; width: number; height: number }

export const LANE_LABELS: Record<string, string> = {
  people: 'People', travels: 'Travels', texts: 'Texts & translations',
  institutions: 'Institutions', events: 'Events', encounters: 'Encounters', negatives: 'Documented negatives',
};
export const PRESETS: Record<string, { lanes: string[]; zoom: string }> = {
  bridges: { lanes: ['people', 'events'], zoom: 'full' },
  moved: { lanes: ['people', 'travels'], zoom: 'full' },
  texts: { lanes: ['texts', 'people'], zoom: 'full' },
  institutions: { lanes: ['institutions', 'events'], zoom: 'modern' },
};
export const ZOOMS: Record<string, number[]> = { full: [300, 2027], B1: [280, 920], B2: [880, 1410], modern: [1890, 2027] };
/** Below this plot width a label sits over its mark instead of beside it. */
export const NARROW = 600;
/** The plot width the build draws for: the figure's plot on a wide screen. */
export const BUILD_W = 1259;
/** The note that stands in the Chosŏn band. The words are the instrument's own and are not edited here. */
const GAP_NOTE = 'Chosŏn: no carried records, a documented finding rather than missing data';
const RIBBON_LABEL = 'Record density (dated carried records / decade)';

export const defaultState = (): TLState => ({
  lanes: new Set(PRESETS.bridges.lanes), domain: ZOOMS.full.slice(),
  corrob: false, context: false, legendary: false, preset: 'bridges',
});

export function visibleMarks(data: TLData, state: TLState): TLMark[] {
  return data.marks.filter((m) => {
    if (!state.lanes.has(m.lane)) return false;
    if (m.legendary && !state.legendary) return false;
    if (m.scope !== 'CARRIED' && !state.context) return false;
    if (state.corrob && m.source_count < 2) return false;
    if (m.end < state.domain[0] || m.start > state.domain[1]) return false;
    return true;
  });
}

export const fmtSpan = (m: { start: number; end: number }) => (m.start === m.end ? `${m.start}` : `${m.start}–${m.end}`);
const isFuzzy = (m: TLMark) => m.precision === 'FLORUIT' || m.precision === 'APPROX';
const isBar = (m: TLMark) => m.kind === 'lifeline' || m.kind === 'institution';
/** The dated ties the export records on a mark: kind, year and the tied record's ID. */
const tiesOf = (m: TLMark) => (m.ticks ?? []).map((tk) => `${tk.kind} ${tk.year} (${tk.ref})`).join(' · ');
const KIND_WORD: Record<string, string> = {
  lifeline: 'Person', institution: 'Institution', event: 'Event', text: 'Text', travel: 'Travel',
  encounter: 'Encounter', negative: 'Documented negative',
};
const BAND_VAR: Record<string, string> = { B1: '--b1', B2: '--b2', B3: '--void', B4: '--b4', B5: '--b5', B6: '--b6' };
const markColour = (band: string) => (BAND_VAR[band] ? `var(${BAND_VAR[band]})` : 'var(--fk-soft)');

const esc = (s: unknown) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] as string));
const f = (n: number) => String(Math.round(n * 100) / 100);
/** Hangul and hanja runs carry lang="ko" wherever the markup is read as text. */
const ko = (html: string) => html.replace(/[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7AF\u3400-\u4DBF\u4E00-\u9FFF]+/g, (r) => `<span lang="ko">${r}</span>`);

// ——— text measurement: Open Sans 600 advance widths in 1/1000 em, read once from the browser
// (canvas measureText on the site's own font stack). Names are set at 500, a little narrower, and a
// small allowance is added, so an estimate errs on the wide side.
const ASCII = [260, 275, 435, 646, 572, 864, 739, 243, 317, 317, 548, 572, 272, 322, 274, 390, 572, 572, 572, 572, 572, 572, 572, 572, 572, 572, 274, 274, 572, 572, 572, 454, 897, 661, 659, 634, 733, 558, 532, 726, 751, 305, 300, 638, 543, 921, 783, 787, 615, 787, 639, 550, 565, 742, 623, 945, 622, 592, 576, 329, 390, 329, 572, 425, 320, 580, 622, 497, 622, 576, 362, 554, 635, 279, 279, 573, 279, 954, 635, 610, 622, 622, 431, 487, 395, 635, 534, 815, 551, 535, 478, 385, 550, 385, 572];
const EXTRA: Record<string, number> = {
  '·': 274, '×': 572, 'è': 576, 'é': 576, 'ñ': 635, 'Ā': 661, 'ā': 580, 'ī': 279, 'Ō': 787, 'Ŏ': 787, 'ŏ': 610,
  'ś': 487, 'ū': 635, 'Ŭ': 742, 'ŭ': 635, 'ḍ': 611, 'ṇ': 611, 'ṣ': 556, 'ṭ': 333, '–': 500, '—': 1000,
  '‘': 193, '’': 193, '“': 397, '”': 397, '…': 816, '→': 1000, '⇄': 1000, '✕': 762,
  '\u00a0': 260,
};
const ALLOW = 1.04;
function tw(s: string, fs: number, track = 0): number {
  let u = 0;
  for (const ch of s) {
    const c = ch.codePointAt(0) as number;
    u += c >= 32 && c < 127 ? ASCII[c - 32] : EXTRA[ch] ?? (c >= 0x2e80 ? 1000 : 640);
  }
  return (u / 1000) * fs * ALLOW + track * fs * s.length;
}
/** Greedy word wrap; nothing is cut. A word wider than the measure may break after a slash or a
 *  hyphen, and if a piece is still too wide it stands alone and the result reports `over`. */
function wrap(s: string, fs: number, maxW: number): { lines: string[]; w: number; over: boolean } {
  const lines: string[] = [];
  let cur = '';
  const add = (piece: string, glue: string) => {
    const next = cur ? cur + glue + piece : piece;
    if (cur && tw(next, fs) > maxW) { lines.push(cur); cur = piece; } else cur = next;
  };
  const words = s.split(' ');
  // the uncertainty mark never stands alone on a line: it stays with the word it follows
  if (words.length > 1 && words[words.length - 1] === '?') { words.pop(); words[words.length - 1] += '\u00a0?'; }
  for (const word of words) {
    if (tw(word, fs) <= maxW) { add(word, ' '); continue; }
    (word.match(/[^/-]+[/-]*|[/-]+/g) ?? [word]).forEach((part, i) => add(part, i ? '' : ' '));
  }
  if (cur) lines.push(cur);
  const w = Math.max(0, ...lines.map((l) => tw(l, fs)));
  return { lines, w, over: w > maxW };
}

interface Box {
  m: TLMark; xs: number; xe: number; gl: number; gr: number; clipL: boolean; clipR: boolean;
  lines: string[]; lw: number; lx: number; x0: number; x1: number; h: number; y: number;
}
/** Each box in turn drops onto whatever already stands in its stretch of the axis. Boxes never
 *  overlap, and where marks crowd together they read downward in date order, the order the arrow
 *  keys and the data table follow. */
function pack(boxes: Box[]): number {
  const placed: Box[] = [];
  let height = 0;
  for (const b of boxes) {
    b.y = Math.max(0, ...placed.filter((p) => p.x0 < b.x1 && b.x0 < p.x1).map((p) => p.y + p.h));
    placed.push(b);
    height = Math.max(height, b.y + b.h);
  }
  return height;
}

export function renderTimeline(data: TLData, state: TLState, opts: { width: number; pages?: Iterable<string>; uid?: string }): TLOut {
  const W = Math.max(220, Math.round(opts.width));
  const uid = opts.uid ?? 'tl';
  const pages = new Set(opts.pages ?? []);
  const narrow = W < NARROW;
  const [t0, t1] = state.domain;
  const FS = narrow ? 12.5 : 13;   // mark labels
  const FT = narrow ? 11.5 : 12;   // ticks, era labels, notes
  const LH = narrow ? 15 : 16;     // label line height
  const BAR = narrow ? 8 : 10;
  const ROW = 20;                  // one-line row, wide layout
  const GLY = 18;                  // the mark's own row under its label, narrow layout
  const PAD = 12;                  // room for the "continues" arrows at either end of the axis
  const MINW = 5;                  // the smallest drawn bar; a shorter span is drawn exactly inside it

  const marks = visibleMarks(data, state);
  const byLane = data.lane_order
    .filter((lane) => state.lanes.has(lane))
    .map((lane) => ({ lane, list: marks.filter((m) => m.lane === lane).sort((a, b) => a.start - b.start || a.end - b.end || (a.id > b.id ? 1 : -1)) }))
    .filter((l) => l.list.length);

  // ——— layout for one gutter width: where each mark and its label stand
  const layout = (G: number) => {
    const xa = PAD, xb = W - (narrow ? PAD : G);
    const x = (yr: number) => xa + ((yr - t0) / (t1 - t0)) * (xb - xa);
    let total = 0, over = false, maxLines = 1;
    const lanes = byLane.map(({ lane, list }) => {
      const boxes: Box[] = list.map((m) => {
        const clipL = m.start < t0, clipR = m.end > t1;
        const xs = x(Math.max(m.start, t0)), xe = x(Math.min(m.end, t1));
        let gl: number, gr: number;
        if (isBar(m) && m.end > m.start) {
          const mid = (xs + xe) / 2;
          gl = Math.min(xs, mid - MINW / 2); gr = Math.max(xe, mid + MINW / 2);
        } else if (isBar(m)) { gl = xs - BAR / 2 - 1; gr = xs + BAR / 2 + 1; }
        else { gl = xs - 6.5; gr = Math.max(xe, xs + 6.5); }
        // a dated tie drawn on a life can stand a little outside a very short bar
        if (isBar(m)) for (const tk of m.ticks ?? []) {
          if (tk.year >= t0 && tk.year <= t1) { gl = Math.min(gl, x(tk.year) - 2.6); gr = Math.max(gr, x(tk.year) + 2.6); }
        }
        if (clipL) gl -= 9;
        if (clipR) gr += 9;
        const text = m.label + (isFuzzy(m) ? ' ?' : '');
        let lines: string[], lw: number, lx: number, x0: number, x1: number, h: number;
        if (narrow) {
          const wr = wrap(text, FS, W - 12);
          if (wr.over) over = true;
          lines = wr.lines; lw = wr.w;
          lx = Math.max(6, Math.min(gl, W - 6 - lw));
          x0 = Math.min(gl, lx) - 3; x1 = Math.max(gr, lx + lw) + 8;
          h = lines.length * LH + GLY;
        } else {
          lx = gr + 6;
          const wr = wrap(text, FS, W - 4 - lx);
          if (wr.over) over = true;
          lines = wr.lines; lw = wr.w;
          x0 = gl - 3; x1 = lx + lw + 12;
          h = Math.max(ROW, lines.length * LH + 4);
        }
        maxLines = Math.max(maxLines, lines.length);
        return { m, xs, xe, gl, gr, clipL, clipR, lines, lw, lx, x0, x1, h, y: 0 };
      });
      const height = pack(boxes);
      total += height;
      return { lane, boxes, height };
    });
    return { lanes, total, over, maxLines, G, x, xa, xb };
  };

  // The gutter that holds the labels of the latest marks. Of the widths at which no word is cut and
  // no label runs past three lines, the one that costs least: a pixel of gutter counts as a pixel
  // of height. Deterministic, so the build and the browser agree.
  let L = layout(0);
  if (!narrow) {
    const cap = Math.floor(W * 0.42);
    const cands: ReturnType<typeof layout>[] = [];
    for (let G = 16; G <= cap; G += 16) cands.push(layout(G));
    const sound = cands.filter((c) => !c.over);
    const pool = sound.filter((c) => c.maxLines <= 3);
    const from = pool.length ? pool : sound.length ? sound : cands.slice(-1);
    L = from.reduce((best, c) => (c.total + c.G < best.total + best.G ? c : best));
  }
  const { x, xa, xb } = L;

  // ——— header: one label per era, joined where the eras are too narrow to label one by one
  const HL = FT + 5;
  const bandEnd = (b: TLBand) => (b.label.match(/(\d{3,4})\s*$/) || [])[1] ?? String(b.end);
  const bandRest = (b: TLBand) => (b.label.startsWith(`${b.id} `) ? b.label.slice(b.id.length + 1) : b.label);
  const vis = data.bands
    .map((b) => ({ b, s: Math.max(b.start, t0), e: Math.min(b.end, t1) }))
    .filter((v) => v.e > v.s)
    .map((v) => ({ ...v, x0: x(v.s), x1: x(v.e) }));
  const SW = 9;                    // the era's colour, as a small square before its label
  const lead = (n: number) => n * (SW + 2) + 3;
  /** A header text: `a` to `b` is the ground it takes (swatches included), `x` where its text starts. */
  interface HText { a: number; b: number; x: number; line: number; text: string; cls: string; sw: string[] }
  const head: HText[] = [];
  const put = (left: number, line: number, text: string, cls: string, sw: string[]) => {
    const x = left + (sw.length ? lead(sw.length) : 0);
    head.push({ a: left, b: x + tw(text, FT), x, line, text, cls, sw });
  };
  let group: typeof vis = [];
  // Eras too narrow for a label of their own share one, set where the first of them begins; when
  // that would run off the chart it is set against the right edge, a line lower if it would cross
  // a label already there.
  const flush = () => {
    if (!group.length) return;
    const a = group[0], z = group[group.length - 1];
    const text = group.length > 1 ? `${a.b.id}–${z.b.id} · ${a.b.start}–${bandEnd(z.b)}` : `${a.b.id} · ${a.b.start}–${bandEnd(a.b)}`;
    const sw = group.map((g) => markColour(g.b.id));
    const need = lead(sw.length) + tw(text, FT);
    const left = Math.max(2, Math.min(a.x0 + 4, W - 3 - need));
    let line = 0;
    while (head.some((h) => h.line === line && h.a - 6 < left + need && left < h.b + 6)) line++;
    put(left, line, text, 'tl-era', sw);
    group = [];
  };
  const late: (typeof vis)[] = [];
  for (const v of vis) {
    const bw = v.x1 - v.x0;
    const full = `${v.b.id} · ${v.b.start}–${bandEnd(v.b)}`;
    const pick = [full, v.b.id].find((t) => 4 + lead(1) + tw(t, FT) + 4 < bw);
    if (!pick) { group.push(v); continue; }
    let left = v.x0 + 4;
    if (group.length) {
      // The narrow eras before this one are lettered from where they begin, and that lettering runs
      // on over this era's ground. This era's label then starts after theirs when its band has the
      // room; when it has not, it keeps its place and theirs waits for a free line, found once
      // every wide era is lettered.
      const a = group[0], z = group[group.length - 1];
      const gneed = lead(group.length) + tw(group.length > 1 ? `${a.b.id}–${z.b.id} · ${a.b.start}–${bandEnd(z.b)}` : `${a.b.id} · ${a.b.start}–${bandEnd(a.b)}`, FT);
      const gleft = Math.max(2, Math.min(a.x0 + 4, W - 3 - gneed));
      const after = gleft + gneed + 10;
      const taken = head.some((h) => h.line === 0 && h.a - 6 < gleft + gneed && gleft < h.b + 6);
      if (after > left && (taken || after + lead(1) + tw(pick, FT) + 4 > v.x1)) { late.push(group); group = []; }
      else { flush(); left = Math.max(left, after); }
    }
    put(left, 0, pick, 'tl-era', [markColour(v.b.id)]);
    const rest = bandRest(v.b);
    const second = [/^\d{3,4}–\d{3,4}$/.test(rest) ? '' : rest, pick === full ? '' : `${v.b.start}–${bandEnd(v.b)}`].find((t) => t && left - v.x0 + tw(t, FT) + 4 < bw);
    if (second) put(left, 1, second, 'tl-era2', []);
  }
  flush();
  for (const g of late) { group = g; flush(); }
  const headLines = Math.max(1, ...head.map((h) => h.line + 1));
  let y = 4 + headLines * HL + 2;

  // ——— the absence: a dotted line across Chosŏn and the note under it, inside the band when it fits
  const gap = data.meta.gaps[0];
  let gapSvg = '';
  const gapOn = gap && gap.start < t1 && gap.end > t0 && t1 - t0 > 600;
  if (gapOn) {
    const g0 = x(Math.max(gap.start, t0)), g1 = x(Math.min(gap.end, t1));
    const inside = wrap(GAP_NOTE, FT, g1 - g0 - 10);
    let lines = inside.lines, nx = g0 + 5;
    if (inside.over || inside.lines.length > 3) {
      const wide = wrap(GAP_NOTE, FT, W - 12);
      lines = wide.lines;
      nx = Math.max(6, Math.min((g0 + g1) / 2 - wide.w / 2, W - 6 - wide.w));
    }
    const ly = y + 5;
    gapSvg = `<path class="fk-m-void tl-void" d="M${f(g0 + 3)} ${f(ly)} H${f(g1 - 3)}"/>`
      + `<text class="tl-note" x="${f(nx)}" y="${f(ly + 6 + FT)}">${lines.map((l, i) => (i ? `<tspan x="${f(nx)}" dy="${FT + 4}">${esc(l)}</tspan>` : esc(l))).join('')}</text>`;
    y = ly + 6 + lines.length * (FT + 4) + 4;
  }
  const lanesTop = y + 6;

  // ——— lanes
  const LHD = 26;
  let body = '';
  const hatchBands = new Set<string>();
  y = lanesTop;
  const dec = (m: TLMark) => {
    const fuzzy = isFuzzy(m);
    const cls = m.single_source ? 'fk-m-hatch' : fuzzy ? 'tl-tint' : 'fk-m-solid';
    if (m.single_source) hatchBands.add(m.band || 'x');
    return { fuzzy, cls: cls + (fuzzy ? ' tl-dash' : ''), fill: m.single_source ? ` fill="url(#${uid}-hatch-${m.band || 'x'})"` : '' };
  };
  for (const { lane, boxes, height } of L.lanes) {
    body += `<path class="tl-rule" d="M0 ${f(y)} H${W}"/>`
      + `<text class="tl-lane" x="4" y="${f(y + 17)}">${esc(LANE_LABELS[lane] ?? lane)}<tspan class="tl-lane-n" dx="6">${boxes.length}</tspan></text>`;
    const top = y + LHD;
    for (const b of boxes) {
      const m = b.m;
      const { fuzzy, cls, fill } = dec(m);
      const by = top + b.y;
      const cy = narrow ? by + b.lines.length * LH + GLY / 2 : by + ROW / 2;
      const span = m.end > m.start;
      const whole = !b.clipL && !b.clipR;
      const key = span ? `marks[id=${m.id}].{start,end}` : `marks[id=${m.id}].start`;
      const val = span ? `${m.start}–${m.end}` : `${m.start}`;
      const geomSpan = whole ? ' data-fk-geom="span-x"' : '';
      const geomAt = whole ? ' data-fk-geom="at-x"' : '';
      let shape = '';
      if (isBar(m)) {
        const wdt = b.xe - b.xs;
        let bl: number, br: number;   // the drawn bar, left and right
        if (!span) {
          bl = b.xs - BAR / 2 - 1; br = b.xs + BAR / 2 + 1;
          shape += `<circle class="tl-shape ${cls}" cx="${f(b.xs)}" cy="${f(cy)}" r="${BAR / 2 + 1}"${geomAt}${fill}/>`;
        } else if (wdt >= MINW) {
          bl = b.xs; br = b.xe;
          shape += `<rect class="tl-shape ${cls}" x="${f(b.xs)}" y="${f(cy - BAR / 2)}" width="${f(wdt)}" height="${BAR}" rx="2"${geomSpan}${fill}/>`;
        } else {
          const mid = (b.xs + b.xe) / 2;
          bl = mid - MINW / 2; br = mid + MINW / 2;
          shape += `<rect class="tl-shape ${cls}" x="${f(bl)}" y="${f(cy - BAR / 2)}" width="${MINW}" height="${BAR}" rx="2"${fill}/>`
            + `<rect class="tl-exact" x="${f(b.xs)}" y="${f(cy - BAR / 2)}" width="${f(wdt)}" height="${BAR}"${geomSpan}/>`;
        }
        // the dated travels, texts and events the export ties to this record, each at its own year;
        // one that falls outside the bar is joined to it by a hairline
        const tks = (m.ticks ?? []).filter((tk) => tk.year >= t0 && tk.year <= t1).map((tk) => x(tk.year));
        const lo = Math.min(bl, ...tks), hi = Math.max(br, ...tks);
        if (bl - lo > 0.5) shape += `<path class="tl-tie" d="M${f(lo)} ${f(cy)} H${f(bl)}"/>`;
        if (hi - br > 0.5) shape += `<path class="tl-tie" d="M${f(br)} ${f(cy)} H${f(hi)}"/>`;
        for (const tx of tks) shape += `<circle class="tl-tk" cx="${f(tx)}" cy="${f(cy)}" r="2.2"/>`;
      } else {
        if (span) shape += `<path class="tl-span${fuzzy ? ' tl-dash' : ''}" d="M${f(b.xs)} ${f(cy)} H${f(b.xe)}"${geomSpan}/>`;
        const at = span ? '' : geomAt;
        const px = b.xs;
        if (m.kind === 'event') {
          shape += `<circle class="tl-shape ${cls}${m.status === 'UNRESOLVED' ? ' tl-unres' : ''}" cx="${f(px)}" cy="${f(cy)}" r="5.5"${at}${fill}/>`;
        } else if (m.kind === 'negative') {
          shape += `<path class="tl-neg" d="M${f(px - 4)} ${f(cy - 4)} L${f(px + 4)} ${f(cy + 4)} M${f(px + 4)} ${f(cy - 4)} L${f(px - 4)} ${f(cy + 4)}"${at}/>`;
        } else {
          const d = m.kind === 'text'
            ? `M${f(px - 5)} ${f(cy + 4)} L${f(px)} ${f(cy - 5)} L${f(px + 5)} ${f(cy + 4)} Z`
            : m.kind === 'travel'
              ? `M${f(px - 5)} ${f(cy)} L${f(px)} ${f(cy - 5)} L${f(px + 5)} ${f(cy)} L${f(px)} ${f(cy + 5)} Z`
              : `M${f(px - 4)} ${f(cy - 4)} H${f(px + 4)} V${f(cy + 4)} H${f(px - 4)} Z`;
          shape += `<path class="tl-shape tl-glyph ${m.single_source ? 'fk-m-hatch' : fuzzy ? 'tl-open' : 'fk-m-solid'}" d="${d}"${at}${fill}/>`;
        }
      }
      if (b.clipL) shape += `<path class="tl-more" d="M${f(b.gl + 6)} ${f(cy - 4)} L${f(b.gl + 2)} ${f(cy)} L${f(b.gl + 6)} ${f(cy + 4)}"/>`;
      if (b.clipR) shape += `<path class="tl-more" d="M${f(b.gr - 6)} ${f(cy - 4)} L${f(b.gr - 2)} ${f(cy)} L${f(b.gr - 6)} ${f(cy + 4)}"/>`;

      const base = narrow ? by + LH - 4 : by + ROW / 2 + FS * 0.36;
      const label = `<text class="tl-name" x="${f(b.lx)}" y="${f(base)}">${b.lines.map((l, i) => (i ? `<tspan x="${f(b.lx)}" dy="${LH}">${esc(l)}</tspan>` : esc(l))).join('')}</text>`;
      const hitX1 = Math.min(W, narrow ? b.x1 - 4 : b.lx + b.lw + 4);
      const hit = `<rect class="fk-hit" x="${f(Math.max(0, b.x0))}" y="${f(by)}" width="${f(hitX1 - Math.max(0, b.x0))}" height="${f(b.h)}"/>`;

      const href = pages.has(m.id) ? `/projects/buddhist-bridges/people/${m.id}/` : '';
      // The export's own category code, as written: a paraphrase could change what it says.
      const sub = m.sub && m.sub.toLowerCase() !== (KIND_WORD[m.kind] ?? '').toLowerCase() ? ` · ${m.sub}` : '';
      const era = data.bands.find((bd) => bd.id === m.band)?.label ?? 'no era recorded in the export';
      const dating = m.precision !== 'EXPLICIT' && m.precision !== 'YEAR' ? ` · ${m.precision.toLowerCase()}` : '';
      const note = [
        `Confidence ${m.confidence}`,
        m.single_source ? 'rests on a single source' : m.source_count > 0 ? `${m.source_count} sources` : 'the export holds no source count for this lane',
        m.status === 'PARTIAL' || m.status === 'UNRESOLVED' ? `status ${m.status.toLowerCase()}` : '',
        m.scope !== 'CARRIED' ? `scope ${m.scope.toLowerCase()}, not carried` : '',
      ].filter(Boolean).join(' · ') + (href ? '\nThe full cited record is on this person’s page.' : '');
      const ties = tiesOf(m);
      body += `<g class="tl-mark${m.scope !== 'CARRIED' ? ' tl-dim' : ''}" style="--fk-mark: ${markColour(m.band)}" data-id="${m.id}"`
        + ` data-tip="${esc(m.label)}" data-tip-v="${esc(`${KIND_WORD[m.kind] ?? m.kind}${sub}\n${era} · ${fmtSpan(m)}${dating}${ties ? `\nDated: ${ties}` : ''}`)}" data-tip-n="${esc(note)}"`
        + `${href ? ` data-href="${href}"` : ''} data-key="${key}" data-v="${val}">`
        + `<title>${esc(`${m.label} (${fmtSpan(m)})`)}</title>${shape}${label}${hit}</g>`;
    }
    y = top + height + 8;
  }
  if (!L.lanes.length) {
    const none = wrap('No mark matches the filters chosen.', FT, W - 12);
    body += `<text class="tl-note" x="6" y="${f(y + FT + 6)}">${none.lines.map((l, i) => (i ? `<tspan x="6" dy="${FT + 4}">${esc(l)}</tspan>` : esc(l))).join('')}</text>`;
    y += none.lines.length * (FT + 4) + 18;
  }

  // ——— record density on the axis: 2px to a record, from zero
  const rd = data.ribbons.record_density;
  const rmax = Math.max(1, ...Object.values(rd));
  const unit = Math.min(2, 30 / rmax);
  const ribLabel = wrap(RIBBON_LABEL, FT, W - 12);
  const ribTop = y + 4;
  const axisY = ribTop + ribLabel.lines.length * (FT + 4) + 6 + unit * rmax;
  let ribbon = `<path class="tl-rule" d="M0 ${f(ribTop - 4)} H${W}"/>`
    + `<text class="tl-note tl-ribbon-label" x="4" y="${f(ribTop + FT + 2)}">${ribLabel.lines.map((l, i) => (i ? `<tspan x="4" dy="${FT + 4}">${esc(l)}</tspan>` : esc(l))).join('')}</text>`;
  const basis = (data.ribbons.basis.split(';')[0] ?? '').replace(/^record_density:\s*/, '');
  for (const [decade, n] of Object.entries(rd)) {
    const yr = +decade;
    if (yr < t0 || yr > t1) continue;
    const bx = x(yr), bw = Math.max(1.5, x(Math.min(yr + 10, t1)) - bx - 1), bh = n * unit;
    const bar = `<rect class="tl-ribbar" x="${f(bx)}" y="${f(axisY - bh)}" width="${f(bw)}" height="${f(bh)}"`;
    ribbon += narrow
      ? `${bar} data-key="ribbons.record_density.${decade}" data-v="${n}"/>`
      : `<g class="tl-rib" data-tip="${decade}s" data-tip-v="${n} dated carried ${n === 1 ? 'record' : 'records'} in the decade" data-tip-n="${esc(basis)}" data-key="ribbons.record_density.${decade}" data-v="${n}">`
        + `<title>${decade}s: ${n}</title>${bar}/><rect class="fk-hit" x="${f(bx)}" y="${f(axisY - unit * rmax - 2)}" width="${f(bw)}" height="${f(unit * rmax + 2)}"/></g>`;
  }

  // ——— axis
  const tickW = tw('2000', FT) + 12;
  let step = t1 - t0 > 1000 ? 200 : t1 - t0 > 200 ? 100 : 20;
  for (const s of [20, 50, 100, 200, 500, 1000]) {
    if (s < step) continue;
    step = s;
    if (((xb - xa) / (t1 - t0)) * s >= tickW) break;
  }
  let axis = `<path class="fk-axis" d="M${f(xa)} ${f(axisY)} H${f(xb)}"/>`;
  let grid = '';
  for (let yr = Math.ceil(t0 / step) * step; yr <= t1; yr += step) {
    const tx = x(yr), half = tw(String(yr), FT) / 2;
    grid += `<path class="fk-grid" d="M${f(tx)} ${f(lanesTop)} V${f(axisY)}"/>`;
    axis += `<path class="fk-axis" d="M${f(tx)} ${f(axisY)} v5"/>`;
    if (tx - half > 1 && tx + half < W - 1) axis += `<text class="tl-tick" x="${f(tx)}" y="${f(axisY + 8 + FT)}" text-anchor="middle">${yr}</text>`;
  }
  const H = Math.ceil(axisY + 8 + FT + 8);

  // ——— era tints (Chosŏn is left bare) and the header
  let tints = '';
  for (const v of vis) {
    if (v.b.id !== 'B3') tints += `<rect class="tl-band" style="--fk-mark: ${markColour(v.b.id)}" x="${f(v.x0)}" y="0" width="${f(v.x1 - v.x0)}" height="${f(axisY)}"/>`;
  }
  let header = '';
  for (const h of head) {
    const ty = 4 + h.line * HL + FT;
    h.sw.forEach((c, i) => {
      header += `<rect class="tl-sw" style="--fk-mark: ${c}" x="${f(h.a + i * (SW + 2))}" y="${f(ty - SW + 0.5)}" width="${SW}" height="${SW}"/>`;
    });
    header += `<text class="${h.cls}" x="${f(h.x)}" y="${f(ty)}">${esc(h.text)}</text>`;
  }

  const defs = hatchBands.size
    ? `<defs>${[...hatchBands].map((b) => `<pattern id="${uid}-hatch-${b}" patternUnits="userSpaceOnUse" width="5" height="5" patternTransform="rotate(45)" style="--fk-mark: ${markColour(b)}"><rect class="tl-hatch-ground" width="5" height="5"/><line class="tl-hatch-line" x1="1" y1="0" x2="1" y2="5"/></pattern>`).join('')}</defs>`
    : '';
  const svg = `<svg class="tl-svg${narrow ? ' tl-narrow' : ''}" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true" focusable="false"`
    + ` data-x-domain="${t0},${t1}" data-x-range="${f(xa)},${f(xb)}" style="--tl-fs: ${FS}px; --tl-ft: ${FT}px">`
    + `${defs}${tints}${grid}${header}${gapSvg}${body}${ribbon}${axis}</svg>`;

  // ——— the same marks as table rows, in the order the arrow keys read them
  const rows = L.lanes.flatMap(({ lane, boxes }) => boxes.map(({ m }) => {
    const name = ko(esc(m.label));
    const cell = pages.has(m.id) ? `<a href="/projects/buddhist-bridges/people/${m.id}/">${name}</a>` : name;
    const src = m.single_source ? '1 (single source)' : m.source_count > 0 ? String(m.source_count) : 'no count in the export';
    return `<tr><th scope="row">${cell}</th><td class="mono">${m.id}</td><td>${esc(LANE_LABELS[lane] ?? lane)}</td><td>${m.band || 'none recorded'}</td>`
      + `<td class="num">${fmtSpan(m)}</td><td>${m.precision.toLowerCase()}</td><td>${tiesOf(m) || 'none'}</td><td>${m.confidence}</td><td>${src}</td><td>${m.status.toLowerCase()}</td><td>${m.scope.toLowerCase()}</td></tr>`;
  })).join('');

  const shown = `${marks.length} ${marks.length === 1 ? 'mark' : 'marks'} shown`;
  const count = `${shown} of ${data.marks.length} in the dataset · scope: ${state.context ? 'carried + context/excluded' : 'carried only'}${state.corrob ? ' · corroborated only' : ''}`;
  const laneParts = L.lanes.map((l) => `${LANE_LABELS[l.lane] ?? l.lane} ${l.boxes.length}`);
  const eraParts = vis.map((v) => `${v.b.id} ${marks.filter((m) => m.band === v.b.id).length}`);
  const summary = marks.length
    ? `Timeline, ${t0} to ${t1}: ${shown}. By lane: ${laneParts.join(', ')}. By era: ${eraParts.join(', ')}. The data table under the chart lists every mark.`
    : `Timeline, ${t0} to ${t1}: no mark matches the filters chosen.`;

  return { svg, rows, count, summary, shown: marks.length, width: W, height: H };
}
