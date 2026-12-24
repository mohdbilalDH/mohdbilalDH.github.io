// Figure kit: one dependency-free script for every figure that opts in with data-fk="read" or
// data-fk="rove". Spec: 24dec/FIGURE_INVENTORY.md section 2; how to use it:
// 24dec/ledgers/figkit-contract.md. Loaded only by FigKit.astro.
//
// A mark is any element with data-tip. Nothing is registered: every listener is delegated from
// the document, so marks a figure draws later behave like the rest. The script draws nothing and
// moves nothing; it shows one readout per figure, lights the mark in hand, and steps through the
// marks from the keyboard. Without it the figure, its <title> texts, caption and table still read.

const d = document;
const ROOT = '[data-fk]';
const MARK = '[data-tip]';
const KEY = '.fk-key[data-series], label[data-series]';
const LINK = 'Open the record';
const SWIPE = 'Swipe sideways to see the whole chart';
const STEPS: [number, string][] = [[-1, 'Previous'], [1, 'Next']];

type State = { shown: Element | null; pinned: Element | null; last: Element | null; lock: string | null };
type How = 'hover' | 'key' | 'pin';

const states = new WeakMap<Element, State>();
const swipes = new WeakMap<Element, HTMLElement>();
const live = new Set<Element>(); // figures that show a readout or hold a locked legend key
let pointer = 'mouse';

const st = (root: Element): State => {
  let s = states.get(root);
  if (!s) states.set(root, (s = { shown: null, pinned: null, last: null, lock: null }));
  return s;
};
const el = (e: Event) => (e.target instanceof Element ? e.target : null);
const rootOf = (n: Element | null) => (n ? n.closest(ROOT) : null);
const markOf = (n: Element | null) => {
  const m = n ? n.closest(MARK) : null;
  return m && rootOf(m) ? m : null;
};
const isRove = (root: Element) => root.getAttribute('data-fk') === 'rove';
const seen = (n: Element) => {
  const r = n.getBoundingClientRect();
  return r.width > 0 || r.height > 0;
};
const byKeyboard = (n: Element) => {
  try {
    return n.matches(':focus-visible');
  } catch {
    return true;
  }
};
const marksOf = (root: Element, within?: Element | null) =>
  Array.from((within || root).querySelectorAll(MARK)).filter((m) => m.closest(ROOT) === root && seen(m));
// Only a same-origin path is ever followed or linked.
const hrefOf = (m: Element) => {
  const h = m.getAttribute('data-href') || (m.localName === 'a' ? m.getAttribute('href') || m.getAttribute('xlink:href') : null);
  return h && h[0] === '/' && h[1] !== '/' ? h : null;
};

function tipOf(root: Element): HTMLElement {
  let tip = root.querySelector<HTMLElement>('.fk-tip');
  if (!tip) {
    tip = d.createElement('div');
    tip.className = 'fk-tip';
    if (root.id) tip.id = `${root.id}-tip`;
    tip.setAttribute('role', 'status');
    tip.setAttribute('aria-live', 'polite');
    tip.hidden = true;
    const plot = root.querySelector('.fk-plot');
    if (plot) plot.after(tip);
    else (root.querySelector('.fig-body') || root).appendChild(tip);
  }
  return tip;
}

// The visible shapes of a mark, without its hit area: the readout sits beside what the reader sees.
function boxOf(mark: Element) {
  let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
  const kids = Array.from(mark.children).filter((c) => !c.matches('.fk-hit, title'));
  for (const n of kids.length ? kids : [mark]) {
    const q = n.getBoundingClientRect();
    if (!q.width && !q.height) continue;
    l = Math.min(l, q.left); t = Math.min(t, q.top); r = Math.max(r, q.right); b = Math.max(b, q.bottom);
  }
  if (l === Infinity) {
    const q = mark.getBoundingClientRect();
    l = q.left; t = q.top; r = q.right; b = q.bottom;
  }
  return { left: l, top: t, right: r, bottom: b, width: r - l };
}

function place(root: Element, tip: HTMLElement, mark: Element) {
  const plot = mark.closest('.fk-plot');
  if (plot && tip.previousElementSibling !== plot) plot.after(tip);
  tip.style.left = tip.style.top = '';
  // At 640px and below, or under a finger, the stylesheet makes it a block under the plot.
  if (getComputedStyle(tip).position !== 'absolute') return;
  const host = (tip.offsetParent || root).getBoundingClientRect();
  const lim = (plot || root).getBoundingClientRect();
  const b = boxOf(mark);
  const w = tip.offsetWidth, h = tip.offsetHeight, gap = 8;
  const ceil = lim.top - host.top;
  let left = Math.max(0, Math.min(b.left + b.width / 2 - w / 2 - host.left, host.width - w));
  let top = b.top - host.top - h - gap;
  // A mark under the plot (an axis strip) asks for its readout below, clear of the marks it names.
  if (mark.getAttribute('data-tip-at') === 'below') top = b.bottom - host.top + gap;
  else if (top < ceil) {
    // No room above inside the plot: stand beside the mark, and only then below it.
    const right = b.right - host.left + gap, before = b.left - host.left - w - gap;
    const mid = Math.max(ceil, Math.min(b.top - host.top, lim.bottom - host.top - h));
    if (right + w <= host.width) { left = right; top = mid; }
    else if (before >= 0) { left = before; top = mid; }
    else top = b.bottom - host.top + gap;
  }
  tip.style.left = `${Math.round(left)}px`;
  tip.style.top = `${Math.round(top)}px`;
}

// Under a finger a thin column is a small target. A pinned readout that sits under the plot carries a
// Previous and a Next button, so every mark can be read without hitting it (WCAG 2.5.8, an equivalent
// control of full size). The bar is a sibling of the readout, not part of its live region.
function steps(root: Element, tip: HTMLElement, mark: Element, open: boolean) {
  let bar = root.querySelector<HTMLElement>('.fk-steps');
  const list = open && getComputedStyle(tip).position !== 'absolute' ? marksOf(root, mark.closest('.fk-plot')) : [];
  const i = list.indexOf(mark);
  if (i < 0 || list.length < 2) {
    if (bar) bar.hidden = true;
    return;
  }
  if (!bar) {
    bar = d.createElement('div');
    bar.className = 'fk-steps';
    for (const [by, text] of STEPS) {
      const b = d.createElement('button');
      b.type = 'button';
      b.className = 'fk-step';
      b.setAttribute('data-fk-step', String(by));
      b.textContent = text;
      bar.appendChild(b);
    }
  }
  if (tip.nextElementSibling !== bar) tip.after(bar);
  bar.querySelectorAll('.fk-step').forEach((b) => {
    const j = i + Number(b.getAttribute('data-fk-step'));
    b.setAttribute('aria-disabled', String(j < 0 || j >= list.length));
  });
  bar.hidden = false;
}

function line(tip: HTMLElement, cls: string, text: string | null) {
  if (!text) return;
  const n = d.createElement('div');
  n.className = cls;
  n.textContent = text;
  tip.appendChild(n);
}

function unlight(root: Element) {
  root.querySelectorAll('.fk-on').forEach((n) => n.classList.remove('fk-on'));
}

function show(root: Element, mark: Element, how: How = 'hover') {
  setup(root);
  const s = st(root);
  if (how === 'pin') s.pinned = mark;
  else if (how === 'key') s.pinned = null;
  else if (s.shown === mark) return;
  unlight(root);
  s.shown = s.last = mark;
  mark.querySelectorAll('title').forEach((t) => t.remove());
  mark.classList.add('fk-on');
  (mark.getAttribute('data-fk-with') || '').split(/\s+/).forEach((id) => {
    const n = id ? d.getElementById(id) : null;
    if (n) n.classList.add('fk-on');
  });
  root.classList.add('fk-active');
  const tip = tipOf(root);
  const open = s.pinned === mark;
  tip.textContent = '';
  line(tip, 'fk-tip-h', mark.getAttribute('data-tip'));
  line(tip, 'fk-tip-v', mark.getAttribute('data-tip-v'));
  line(tip, 'fk-tip-n', mark.getAttribute('data-tip-n'));
  const href = open ? hrefOf(mark) : null;
  if (href) {
    const a = d.createElement('a');
    a.className = 'fk-tip-a';
    a.href = href;
    a.textContent = LINK;
    tip.appendChild(a);
  }
  tip.classList.toggle('fk-open', open);
  tip.hidden = false;
  place(root, tip, mark);
  steps(root, tip, mark, open);
  live.add(root);
  root.dispatchEvent(new CustomEvent('fk:show', { detail: mark, bubbles: true }));
}

function clear(root: Element) {
  const s = st(root);
  if (!s.shown) return;
  s.shown = null;
  unlight(root);
  root.classList.remove('fk-active');
  const tip = root.querySelector<HTMLElement>('.fk-tip');
  if (tip) {
    tip.hidden = true;
    tip.classList.remove('fk-open');
  }
  const bar = root.querySelector<HTMLElement>('.fk-steps');
  if (bar) bar.hidden = true;
  if (!s.lock) live.delete(root);
  root.dispatchEvent(new CustomEvent('fk:clear', { bubbles: true }));
}

// What the figure falls back to when the pointer or the focus leaves a mark.
function rest(root: Element, blurred = false) {
  const s = st(root);
  const a = blurred ? null : d.activeElement;
  if (s.pinned && s.pinned.isConnected && seen(s.pinned)) show(root, s.pinned, 'pin');
  else if (a && rootOf(a) === root && isRove(root) && a.matches(MARK)) show(root, a, 'key');
  else if (a && rootOf(a) === root && a.matches('.fk-plot') && byKeyboard(a) && s.last && seen(s.last)) show(root, s.last, 'key');
  else {
    s.pinned = null;
    clear(root);
  }
}

function series(root: Element, name: string | null) {
  root.querySelectorAll('[data-series]').forEach((n) => {
    if (n.matches('.fk-key, label')) return;
    n.classList.toggle('fk-dim', !!name && n.getAttribute('data-series') !== name);
  });
}

function lock(root: Element, name: string | null) {
  const s = st(root);
  s.lock = name;
  root.querySelectorAll('.fk-key[data-series]').forEach((k) => k.setAttribute('aria-pressed', String(k.getAttribute('data-series') === name)));
  series(root, name);
  if (name) live.add(root);
  else if (!s.shown) live.delete(root);
}

function dismiss(root: Element) {
  st(root).pinned = null;
  clear(root);
  lock(root, null);
}

// How many marks make a row, for the up and down arrows: a number, or "auto" to count the first row as laid out.
function colsOf(root: Element, list: Element[]) {
  const v = root.getAttribute('data-fk-cols');
  if (v !== 'auto') return Number(v) || 1;
  const top = list[0].getBoundingClientRect().top;
  return list.filter((m) => Math.abs(m.getBoundingClientRect().top - top) < 2).length || 1;
}

// One mark stays in the tab order; the arrow keys reach the rest.
function roving(root: Element, current?: Element) {
  const all = Array.from(root.querySelectorAll(MARK)).filter((m) => m.closest(ROOT) === root);
  const cur = current || all.find((m) => m.getAttribute('tabindex') === '0' && seen(m)) || all.find(seen) || all[0];
  all.forEach((m) => m.setAttribute('tabindex', m === cur ? '0' : '-1'));
}

function swipe(plot: Element) {
  const scrolls = plot.scrollWidth > plot.clientWidth + 1;
  let p = swipes.get(plot);
  if (!p) {
    if (!scrolls) return;
    p = d.createElement('p');
    p.className = 'fk-swipe';
    p.setAttribute('aria-hidden', 'true');
    p.textContent = SWIPE;
    plot.after(p);
    swipes.set(plot, p);
  }
  p.hidden = !scrolls;
}

function setup(root: Element) {
  if (root.classList.contains('fk-ready')) return;
  root.classList.add('fk-ready');
  // The <title> of a mark is the readout of a page without this script. The listeners below are
  // attached before the first setup runs, so taking the titles out here never leaves a gap.
  root.querySelectorAll(`${MARK} title`).forEach((t) => t.remove());
  root.querySelectorAll<HTMLElement>('.fk-hint').forEach((h) => { h.hidden = false; });
  if (isRove(root)) roving(root);
  tipOf(root);
  root.querySelectorAll('.fk-plot').forEach(swipe);
}

// ---------- pointer ----------
d.addEventListener('pointerdown', (e) => { pointer = e.pointerType || 'mouse'; }, true);
d.addEventListener('touchstart', () => { pointer = 'touch'; }, { capture: true, passive: true });

d.addEventListener('pointerover', (e) => {
  if (e.pointerType === 'touch') return;
  const t = el(e);
  if (!t) return;
  const key = t.closest(KEY);
  const kr = rootOf(key);
  if (key && kr) return series(kr, key.getAttribute('data-series'));
  const m = markOf(t);
  if (m) show(rootOf(m)!, m);
});

d.addEventListener('pointerout', (e) => {
  if (e.pointerType === 'touch') return;
  const t = el(e);
  if (!t) return;
  const to = e.relatedTarget instanceof Element ? e.relatedTarget : null;
  const key = t.closest(KEY);
  const kr = rootOf(key);
  if (key && kr) {
    if (!(to && key.contains(to))) series(kr, st(kr).lock);
    return;
  }
  const m = markOf(t);
  if (!m || (to && m.contains(to))) return;
  const root = rootOf(m)!;
  if (to && markOf(to) && rootOf(to) === root) return; // the next mark takes over
  rest(root);
});

d.addEventListener('click', (e) => {
  const t = el(e);
  if (!t) return;
  const key = t.closest('.fk-key[data-series]');
  const kr = rootOf(key);
  if (key && kr) {
    const name = key.getAttribute('data-series');
    return lock(kr, st(kr).lock === name ? null : name);
  }
  const by = t.closest('.fk-step');
  const br = rootOf(by);
  if (by && br) {
    // Previous or Next: the neighbouring mark takes the pinned readout; a plot that scrolls sideways follows it.
    const cur = st(br).pinned || st(br).shown;
    if (!cur || by.getAttribute('aria-disabled') === 'true') return;
    const plot = cur.closest('.fk-plot');
    const list = marksOf(br, plot);
    const next = list[list.indexOf(cur) + Number(by.getAttribute('data-fk-step'))];
    if (!next) return;
    if (plot && plot.scrollWidth > plot.clientWidth + 1) {
      const p = plot.getBoundingClientRect(), b = boxOf(next);
      if (b.left < p.left) plot.scrollLeft -= p.left - b.left + 16;
      else if (b.right > p.right) plot.scrollLeft += b.right - p.right + 16;
    }
    return show(br, next, 'pin');
  }
  if (t.closest('.fk-tip')) return; // the readout's own link
  const m = markOf(t);
  const root = rootOf(m);
  // A tap or click anywhere else lets go of every other figure's readout.
  live.forEach((r) => {
    if (r !== root && st(r).shown) {
      st(r).pinned = null;
      clear(r);
    }
  });
  if (!m || !root) return;
  const s = st(root);
  const touch = e.detail > 0 && pointer !== 'mouse';
  if (isRove(root)) {
    // The link's own click, except the first tap of a finger, which reads before it opens.
    if (touch && s.pinned !== m) {
      if (m.localName === 'a') e.preventDefault();
      show(root, m, 'pin');
    }
    return;
  }
  if (touch) {
    e.preventDefault();
    return show(root, m, 'pin');
  }
  const href = hrefOf(m);
  if (href) {
    if (m.localName !== 'a') location.assign(href);
    return;
  }
  if (s.pinned === m) {
    s.pinned = null;
    root.querySelector('.fk-tip')?.classList.remove('fk-open');
    const bar = root.querySelector<HTMLElement>('.fk-steps');
    if (bar) bar.hidden = true;
  } else show(root, m, 'pin');
});

// ---------- keyboard ----------
d.addEventListener('focusin', (e) => {
  const t = el(e);
  const root = rootOf(t);
  if (!t || !root) return;
  const key = t.closest(KEY);
  if (key) {
    if (byKeyboard(t)) series(root, key.getAttribute('data-series'));
    return;
  }
  if (isRove(root)) {
    if (t.matches(MARK)) {
      roving(root, t);
      show(root, t, st(root).pinned === t ? 'pin' : 'key');
    }
    return;
  }
  if (t.matches('.fk-plot') && byKeyboard(t)) {
    const s = st(root);
    const list = marksOf(root, t);
    const m = s.last && list.includes(s.last) ? s.last : list[0];
    if (m) show(root, m, 'key');
  }
});

d.addEventListener('focusout', (e) => {
  const t = el(e);
  const root = rootOf(t);
  if (!t || !root) return;
  if (t.closest(KEY)) return series(root, st(root).lock);
  const to = e.relatedTarget instanceof Element ? e.relatedTarget : null;
  if (isRove(root)) {
    if (t.matches(MARK) && !(to && to.matches(MARK) && rootOf(to) === root)) rest(root, true);
  } else if (t.matches('.fk-plot')) rest(root, true);
});

d.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    Array.from(live).forEach(dismiss);
    return;
  }
  const t = el(e);
  const root = rootOf(t);
  if (!t || !root || e.altKey || e.ctrlKey || e.metaKey) return;
  const rove = isRove(root);
  if (rove ? !t.matches(MARK) : !t.matches('.fk-plot')) return;
  const list = marksOf(root, rove ? null : t);
  if (!list.length) return;
  const s = st(root);
  const cur = rove ? t : s.shown;
  const i = cur ? list.indexOf(cur) : -1;
  const row = rove ? colsOf(root, list) : 1;
  const step = ({ ArrowRight: 1, ArrowLeft: -1, ArrowDown: row, ArrowUp: -row } as Record<string, number>)[e.key];
  let j: number;
  if (step !== undefined) {
    j = i < 0 ? 0 : i + step;
    if (j < 0 || j >= list.length) j = Math.abs(step) > 1 ? i : Math.max(0, Math.min(j, list.length - 1));
  } else if (e.key === 'Home') j = 0;
  else if (e.key === 'End') j = list.length - 1;
  else if (e.key === 'Enter' && !rove) {
    const href = cur ? hrefOf(cur) : null;
    if (href) location.assign(href);
    return;
  } else return;
  e.preventDefault();
  const next = list[j];
  if (rove) (next as HTMLElement).focus();
  else {
    show(root, next, 'key');
    next.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
  }
});

// ---------- a figure's own script ----------
// A figure that rewrites a mark's data-tip attributes, or draws, removes or hides marks, says so:
// root.dispatchEvent(new CustomEvent('fk:refresh', { bubbles: true })). The readout is rebuilt
// from the mark it shows (or let go if that mark has gone), new marks lose their <title>, and a
// rove figure gets its one tab stop back.
d.addEventListener('fk:refresh', (e) => {
  const root = rootOf(el(e));
  if (!root) return;
  setup(root);
  root.querySelectorAll(`${MARK} title`).forEach((t) => t.remove());
  if (isRove(root)) roving(root);
  root.querySelectorAll('.fk-plot').forEach(swipe);
  const s = st(root);
  const m = s.shown;
  if (!m) return;
  if (!m.isConnected || !seen(m)) {
    s.pinned = null;
    return clear(root);
  }
  s.shown = null;
  show(root, m, s.pinned === m ? 'pin' : 'hover');
});

// ---------- resize: the readout follows its mark, a variant that left takes its readout with it ----------
let frame = 0;
addEventListener('resize', () => {
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(() => {
    live.forEach((root) => {
      const s = st(root);
      if (!s.shown) return;
      if (seen(s.shown)) place(root, tipOf(root), s.shown);
      else {
        s.pinned = null;
        clear(root);
      }
    });
    d.querySelectorAll(ROOT).forEach((root) => {
      if (isRove(root)) roving(root);
      root.querySelectorAll('.fk-plot').forEach(swipe);
    });
  });
});

// ---------- start ----------
function start() {
  d.documentElement.setAttribute('data-figkit', '1');
  d.querySelectorAll(ROOT).forEach(setup);
}
if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start);
else start();
d.addEventListener('astro:page-load', start);
