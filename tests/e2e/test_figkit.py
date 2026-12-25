# The figure kit (src/scripts/figkit.ts, src/styles/figkit.css, FigureFrame's kit="read|rove").
# Nothing here names a figure: the test finds every [data-fk] root on every route and holds each
# one to the same behaviour, then checks the numbers a figure declares (data-key + data-v) against
# the JSON file it names (data-fk-json) and the shapes it declares (data-fk-geom) against its scale.
# How a figure opts in is written down in 24dec/ledgers/figkit-contract.md.
import json
import pathlib
import re

from playwright.sync_api import TimeoutError as Late

from _lib import Browser, BASE, ROUTES, check

SITE = pathlib.Path(__file__).resolve().parents[2]
PAGES = [r for r in ROUTES if r != "/no-such-page/"]
WIDTHS = [320, 390, 640, 768, 1024, 1280, 1440]  # the widths the lettering is checked at
TOL = 0.5  # viewBox units a drawn shape may differ from its value


# ---------- data-key: a path into the JSON file ----------
def _tokens(key):
    """Split on dots, but not inside [...] or {...}: selector values hold dots and spaces."""
    out, buf, depth = [], "", 0
    for ch in key:
        if ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == "." and depth == 0:
            out.append(buf)
            buf = ""
        else:
            buf += ch
    out.append(buf)
    return out


def _text(v):
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def resolve(data, key):
    """print_series.rows[year=2019].total · coverage[source=GDELT DOC 2.0].{start,end} ·
    records[kind=temple].#count · rows.#sum:total · list[2].name"""
    cur, many = data, False
    for seg in _tokens(key):
        if seg.startswith("{") and seg.endswith("}"):
            if many:
                if len(cur) != 1:
                    raise KeyError(f"a selector matched {len(cur)} items where one is needed")
                cur, many = cur[0], False
            return "–".join(_text(cur[f.strip()]) for f in seg[1:-1].split(","))
        if seg == "#count":
            return len(cur)
        if seg.startswith("#sum:"):
            return sum(x[seg[5:]] for x in cur)
        if many:
            if len(cur) != 1:
                raise KeyError(f"a selector matched {len(cur)} items where one is needed")
            cur, many = cur[0], False
        m = re.match(r"^([^\[\]]*)((?:\[[^\]]*\])*)$", seg)
        if not m:
            raise KeyError(f"cannot read '{seg}'")
        if m.group(1):
            cur = cur[m.group(1)]
        for sel in re.findall(r"\[([^\]]*)\]", m.group(2)):
            if "=" in sel:
                f, v = sel.split("=", 1)
                cur, many = [x for x in cur if _text(x.get(f)) == v], True
            else:
                if many:
                    raise KeyError(f"[{sel}] cannot index a selection")
                cur = cur[int(sel)]
    if many:
        if len(cur) != 1:
            raise KeyError(f"a selector matched {len(cur)} items where one is needed")
        cur = cur[0]
    return cur


def same(drawn, held):
    """data-v against the value in the file: numbers as numbers, everything else as text."""
    try:
        return abs(float(drawn) - float(held)) < 1e-9
    except (TypeError, ValueError):
        return str(drawn) == _text(held)


_probe = {"rows": [{"y": 1, "n": 2, "k": "a.b (c)"}, {"y": 2, "n": 5, "k": "d"}], "span": {"from": 3, "to": 9}, "t": 7}
assert resolve(_probe, "t") == 7 and resolve(_probe, "rows[y=2].n") == 5 and resolve(_probe, "rows[1].k") == "d"
assert resolve(_probe, "rows[k=a.b (c)].{y,n}") == "1–2" and resolve(_probe, "span.{from,to}") == "3–9"
assert resolve(_probe, "rows.#count") == 2 and resolve(_probe, "rows[y=1].#count") == 1 and resolve(_probe, "rows.#sum:n") == 7
assert same("7", 7) and same("14.30", 14.3) and same("1–2", "1–2") and not same("8", 7)

# ---------- what the page is asked ----------
HELP = """
const root = document.getElementById(a.id);
const seen = (n) => { const r = n.getBoundingClientRect(); return r.width > 0 || r.height > 0; };
const own = (sel) => Array.from(root.querySelectorAll(sel)).filter((n) => n.closest('[data-fk]') === root);
const marks = () => own('[data-tip]').filter(seen);
const squash = (s) => (s || '').replace(/\\s+/g, ' ').trim();
const pointFor = (mark) => {
  mark.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' });
  const hits = Array.from(mark.children).filter((c) => c.matches('.fk-hit'));
  for (const n of hits.concat([mark], Array.from(mark.children))) {
    const r = n.getBoundingClientRect();
    if (!r.width && !r.height) continue;
    for (const [fx, fy] of [[.5, .5], [.25, .5], [.75, .5], [.5, .25], [.5, .75], [.1, .5], [.9, .5], [.5, .1], [.5, .9]]) {
      const x = r.left + r.width * fx, y = r.top + r.height * fy;
      if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
      const e = document.elementFromPoint(x, y);
      if (e && e.closest('[data-tip]') === mark) return [x, y];
    }
  }
  return null;
};
const name = (n) => n.id ? '#' + n.id : squash(n.getAttribute('data-tip')).slice(0, 40);
const rect = (n) => { const q = n.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; };
const hull = (rs) => [Math.min(...rs.map((q) => q[0])), Math.min(...rs.map((q) => q[1])), Math.max(...rs.map((q) => q[2])), Math.max(...rs.map((q) => q[3]))];
const meet = (p, q, by) => Math.min(p[2], q[2]) - Math.max(p[0], q[0]) > by && Math.min(p[3], q[3]) - Math.max(p[1], q[1]) > by;
// the shapes of a mark that a reader sees: not its hit area
const parts = (mark) => {
  const kids = Array.from(mark.children).filter((c) => !c.matches('.fk-hit, title') && seen(c));
  return (kids.length ? kids : [mark]).map(rect);
};
// ... and of those, the ones that are painted: what a readout laid over the mark would hide
const LEAF = 'rect, circle, ellipse, path, line, polyline, polygon, text, image, use';
const blank = (p) => p === 'none' || p === 'transparent' || /[,/]\\s*0\\)$/.test(p);
const ink = (mark) => {
  if (!(mark instanceof SVGElement)) return parts(mark);
  const out = [];
  for (const n of mark.matches(LEAF) ? [mark] : Array.from(mark.querySelectorAll(LEAF))) {
    if (!seen(n) || n.closest('.fk-hit')) continue;
    const cs = getComputedStyle(n);
    if (cs.visibility === 'hidden') continue;
    const fill = !blank(cs.fill) && Number(cs.fillOpacity) > 0;
    const line = !blank(cs.stroke) && Number(cs.strokeOpacity) > 0 && parseFloat(cs.strokeWidth) > 0;
    if (!fill && !line && !n.matches('image, use')) continue;
    let up = n;
    for (; up && Number(getComputedStyle(up).opacity) > 0; up = up.parentElement) if (up === mark) break;
    if (up === mark) out.push(rect(n));
  }
  return out;
};
// What there is to see of a mark: its shapes (and its own box, for a line of HTML), as far as the boxes that
// clip them without scrolling let them show: a rule drawn past its chart's edge is not there to be seen.
const frame = (mark) => {
  const whole = hull(parts(mark).concat(mark instanceof SVGElement ? [] : [rect(mark)]));
  let [l, t, r, b] = whole;
  for (let n = mark.parentElement; n && n !== document.documentElement; n = n.parentElement) {
    const svg = n instanceof SVGElement;
    if (svg && n.localName !== 'svg') continue;
    const s = getComputedStyle(n), q = n.getBoundingClientRect();
    if (s.overflowX !== 'visible' && (svg || n.scrollWidth <= n.clientWidth + 1)) { l = Math.max(l, q.left); r = Math.min(r, q.right); }
    if (s.overflowY !== 'visible' && (svg || n.scrollHeight <= n.clientHeight + 1)) { t = Math.max(t, q.top); b = Math.min(b, q.bottom); }
  }
  return r > l && b > t ? [l, t, r, b] : whole;
};
// The window a mark shows through: the screen, cut by every box around the mark that clips or scrolls.
const pane = (mark) => {
  let l = 0, t = 0, r = document.documentElement.clientWidth, b = document.documentElement.clientHeight;
  for (let n = mark.parentElement; n && n !== document.documentElement; n = n.parentElement) {
    if (n instanceof SVGElement && n.localName !== 'svg') continue;
    const s = getComputedStyle(n), q = n.getBoundingClientRect();
    if (s.overflowX !== 'visible') { l = Math.max(l, q.left); r = Math.min(r, q.right); }
    if (s.overflowY !== 'visible') { t = Math.max(t, q.top); b = Math.min(b, q.bottom); }
  }
  return [l, t, r, b];
};
// What lies over the page: every fixed or sticky box on screen that is neither around the mark nor part of it
// (the section nav, the edition's header, the figure's own readout and step bar).
const lids = (mark) => Array.from(document.querySelectorAll('body *')).filter((n) => {
  if (n.contains(mark) || mark.contains(n)) return false;
  const s = getComputedStyle(n);
  return (s.position === 'fixed' || s.position === 'sticky') && s.visibility !== 'hidden' && seen(n);
}).map((n) => ({ what: n.matches('.fk-tip') ? 'the readout' : n.matches('.fk-steps') ? 'the step bar' : n.localName + (n.classList[0] ? '.' + n.classList[0] : ''), box: rect(n) }));
// Where a mark lies: the flaws a reader would see, the roof of the screen at the mark's column (what is stuck
// to its top), and the band that is free for the mark: its window, under the roof and above what is stuck to
// the foot of the screen.
const sight = (mark) => {
  let [l, t, r, b] = frame(mark);
  if (r - l < 2) { l = (l + r) / 2 - 1; r = l + 2; }
  const [pl, pt, pr, pb] = pane(mark), over = lids(mark), flaws = [];
  const above = over.filter((o) => Math.min(o.box[2], r) - Math.max(o.box[0], l) > 1);
  let roof = 0, foot = document.documentElement.clientHeight;
  for (let i = 0; i < 4; i++) for (const o of above) {
    if (o.box[1] <= roof + 1 && o.box[3] > roof && o.box[3] < foot) roof = o.box[3];
    if (o.box[3] >= foot - 1 && o.box[1] < foot && o.box[1] > roof) foot = o.box[1];
  }
  const top = Math.max(pt, roof), bottom = Math.min(pb, foot);
  // a mark bigger than the free band can only show where it starts
  const tall = b - t > bottom - top + 1, wide = r - l > pr - pl + 1;
  if (tall) b = Math.min(b, bottom);
  if (wide) r = Math.min(r, pr);
  if (b - t < 2) { t = (t + b) / 2 - 1; b = t + 2; }
  if (l < pl - 1 || r > pr + 1 || t < pt - 1 || b > pb + 1) flaws.push('outside the visible area');
  for (const o of over) if (meet([l, t, r, b], o.box, 1)) flaws.push('under ' + o.what);
  return { flaws, big: tall || wide, band: [top, bottom], roof };
};
"""


def ask(pg, rid, body, **more):
    return pg.evaluate("(a) => {" + HELP + body + "}", {"id": rid, **more})


def roots(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('[data-fk]')).map((r) => ({
        id: r.id, mode: r.getAttribute('data-fk'), twins: r.id ? document.querySelectorAll('[id="' + r.id + '"]').length : 0 }))""")


def state(pg, rid):
    return ask(pg, rid, """
      // fk:show names the mark in hand; a mark it lights with data-fk-with is lit too, but is not it
      const tips = own('.fk-tip'), tip = tips[0], on = (window.__fkShown || {})[root.id] || null;
      const plot = on ? on.closest('.fk-plot') : null;
      const sibs = on ? marks().filter((m) => !plot || m.closest('.fk-plot') === plot) : [];
      const box = tip ? tip.getBoundingClientRect() : null;
      const f = document.activeElement;
      return { tips: tips.length, hidden: !tip || tip.hidden || !seen(tip), text: tip ? squash(tip.textContent) : '',
        w: box ? box.width : 0, h: box ? box.height : 0, open: !!tip && tip.classList.contains('fk-open'),
        attrs: tip ? [tip.id, tip.getAttribute('role'), tip.getAttribute('aria-live')] : null,
        fixed: tip ? getComputedStyle(tip).position : '', active: root.classList.contains('fk-active'),
        lit: !!on && on.classList.contains('fk-on'),
        on: on ? squash(on.getAttribute('data-tip')) : null, at: on ? sibs.indexOf(on) : -1, of: sibs.length,
        focus: f && f.closest('[data-fk]') === root ? (f.matches('.fk-plot') ? 'plot' : f.matches('[data-tip]') ? 'mark' : 'other') : null,
        zero: own('[data-tip][tabindex="0"]').length, dim: own('.fk-dim').length,
        wide: document.documentElement.scrollWidth - innerWidth };""")


def marks(pg, rid):
    return ask(pg, rid, """return marks().map((m) => ({ tip: squash(m.getAttribute('data-tip')),
      href: m.getAttribute('data-href') || (m.localName === 'a' ? m.getAttribute('href') : null), tag: m.localName }));""")


def point(pg, rid, i):
    return ask(pg, rid, "return pointFor(marks()[a.i]);", i=i)


def unreachable(pg, rid):
    return ask(pg, rid, "return marks().filter((m) => !pointFor(m)).map(name);")


def by_keyboard(pg, rid, what):
    """Put the focus on the figure's plot or roving mark the way a reader does: with Tab."""
    ok = ask(pg, rid, """const n = a.what === 'plot' ? own('.fk-plot').filter((p) => seen(p) && marks().some((m) => p.contains(m)))[0]
        : a.what === 'mark' ? own('[data-tip][tabindex="0"]')[0]
        : Array.from(root.querySelectorAll('a[href], button, input, select, textarea, summary, [tabindex]'))
            .filter((n) => n.tabIndex >= 0 && !n.disabled && seen(n))[0];
      if (!n) return false; n.focus(); return document.activeElement === n;""", what=what)
    if ok:
        pg.keyboard.press("Shift+Tab")
        pg.keyboard.press("Tab")
    return ok


def geometry(pg, rid):
    """Every [data-fk-geom] shape of the variant on screen, measured in its svg's viewBox units."""
    return ask(pg, rid, """
      const nums = (s) => (s || '').split(',').map(Number);
      return own('[data-fk-geom]').map((n) => {
        const svg = n.ownerSVGElement;
        if (!svg) return { name: name(n), err: 'not inside an svg' };
        if (!seen(svg)) return null;
        const b = n.getBBox(), m = svg.getScreenCTM().inverse().multiply(n.getScreenCTM());
        const p = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]
          .map(([x, y]) => new DOMPoint(x, y).matrixTransform(m));
        const xs = p.map((q) => q.x), ys = p.map((q) => q.y), holder = n.closest('[data-v]'), near = n.closest('[id]');
        return { name: (near && near !== root ? '#' + near.id + ' ' : '') + (n.getAttribute('data-key') || n.getAttribute('class') || n.localName),
          kind: n.getAttribute('data-fk-geom'), v: holder ? holder.getAttribute('data-v') : null,
          x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys),
          xd: nums(svg.getAttribute('data-x-domain')), xr: nums(svg.getAttribute('data-x-range')),
          yd: nums(svg.getAttribute('data-y-domain')), yr: nums(svg.getAttribute('data-y-range')) };
      }).filter(Boolean);""")


def check_geometry(tag, shapes):
    bad = []
    for s in shapes:
        if s.get("err"):
            bad.append(f"{s['name']}: {s['err']}")
            continue
        axis = "x" if s["kind"].endswith("-x") else "y"
        d, r = s[axis + "d"], s[axis + "r"]
        lo, hi = s[axis + "0"], s[axis + "1"]
        if len(d) != 2 or len(r) != 2 or d[0] == d[1] or any(v is None or v != v for v in d + r):
            bad.append(f"{s['name']}: the svg carries no data-{axis}-domain and data-{axis}-range")
            continue
        per = (r[1] - r[0]) / (d[1] - d[0])
        at = lambda v: r[0] + (v - d[0]) * per
        try:
            if s["kind"].startswith("bar-"):
                want, got = abs(float(s["v"]) * per), hi - lo
                if abs(want - got) > TOL:
                    bad.append(f"{s['name']}: {s['v']} should be {want:.2f} long, is {got:.2f}")
            elif s["kind"].startswith("span-"):
                m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*[–-]\s*(-?\d+(?:\.\d+)?)\s*$", s["v"] or "")
                a, z = sorted([at(float(m.group(1))), at(float(m.group(2)))])
                if abs(a - lo) > TOL or abs(z - hi) > TOL:
                    bad.append(f"{s['name']}: {s['v']} should run {a:.2f} to {z:.2f}, runs {lo:.2f} to {hi:.2f}")
            elif s["kind"].startswith("at-"):
                want, got = at(float(s["v"])), (lo + hi) / 2
                if abs(want - got) > TOL:
                    bad.append(f"{s['name']}: {s['v']} should sit at {want:.2f}, sits at {got:.2f}")
            else:
                bad.append(f"{s['name']}: unknown data-fk-geom '{s['kind']}'")
        except (TypeError, ValueError, AttributeError):
            bad.append(f"{s['name']}: data-v '{s['v']}' is not a value a {s['kind']} shape can be checked against")
    check(bad == [], f"{tag}: {len(shapes)} drawn shapes match their values on the declared scale" + (f": {bad[:6]}" if bad else ""))


def lettering(pg, rid):
    """SVG lettering that is cut off by its chart, or printed over other lettering."""
    return ask(pg, rid, """
      const out = [];
      for (const svg of own('svg')) {
        if (svg.ownerSVGElement || !seen(svg)) continue;
        const clip = getComputedStyle(svg).overflow === 'visible' ? (svg.closest('.fk-plot') || root) : svg;
        const edge = clip.getBoundingClientRect();
        const texts = Array.from(svg.querySelectorAll('text')).filter((t) => {
          if (!squash(t.textContent) || !seen(t)) return false;
          if (getComputedStyle(t).visibility === 'hidden') return false;
          for (let n = t; n && n !== svg.parentNode; n = n.parentNode) if (getComputedStyle(n).opacity === '0') return false;
          return true;
        }).map((t) => ({ s: squash(t.textContent), r: t.getBoundingClientRect() }));
        for (const t of texts) {
          if (t.r.left < edge.left - 1 || t.r.right > edge.right + 1 || t.r.top < edge.top - 1 || t.r.bottom > edge.bottom + 1)
            out.push('cut off: "' + t.s.slice(0, 40) + '"');
        }
        for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
          const p = texts[i], q = texts[j];
          if (p.s === q.s) continue;
          const w = Math.min(p.r.right, q.r.right) - Math.max(p.r.left, q.r.left);
          const h = Math.min(p.r.bottom, q.r.bottom) - Math.max(p.r.top, q.r.top);
          if (w <= 0 || h <= 0) continue;
          const small = Math.min(p.r.width * p.r.height, q.r.width * q.r.height);
          if (small > 0 && (w * h) / small > 0.3) out.push('"' + p.s.slice(0, 30) + '" over "' + q.s.slice(0, 30) + '"');
        }
      }
      return out;""")


def reconcile(tag, pg, rid):
    """Every element that names a key holds the value the JSON file holds."""
    keyed = ask(pg, rid, """return own('[data-key]').map((n) => { const f = n.closest('[data-fk-json]');
        return { key: n.getAttribute('data-key'), v: n.getAttribute('data-v'), file: f ? f.getAttribute('data-fk-json') : null }; });""")
    source = ask(pg, rid, "return root.getAttribute('data-fk-json');")
    check(source is not None, f"{tag}: names its data file in data-fk-json (or says data-fk-json=\"none\")")
    if source == "none" and not keyed:
        print(f"note: {tag}: declares no data file (data-fk-json=\"none\"); nothing to reconcile")
        return
    check(len(keyed) > 0, f"{tag}: declares the values it draws (data-key + data-v)")
    files, bad = {}, []
    for k in keyed:
        f = k["file"]
        if not f or f == "none":
            bad.append(f"{k['key']}: no data-fk-json above it")
            continue
        if f not in files:
            path = (SITE / f).resolve()
            check(path.is_file() and SITE in path.parents and path.suffix == ".json", f"{tag}: {f} is a JSON file of this site")
            files[f] = json.loads(path.read_text(encoding="utf-8"))
        if k["v"] is None:
            bad.append(f"{k['key']}: no data-v")
            continue
        try:
            held = resolve(files[f], k["key"])
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
            bad.append(f"{k['key']}: not in {f} ({e})")
            continue
        if isinstance(held, (dict, list)) or not same(k["v"], held):
            bad.append(f"{k['key']}: drawn {k['v']}, file holds {type(held).__name__ if isinstance(held, (dict, list)) else _text(held)}")
    check(bad == [], f"{tag}: {len(keyed)} declared values equal {', '.join(sorted(files)) or 'the data file'}" + (f": {bad[:6]}" if bad else ""))


def settle(pg, ms=120):
    pg.wait_for_timeout(ms)


# The kit's own events say which mark a figure is showing.
LISTEN = """window.__fkShown = {};
document.addEventListener('fk:show', (e) => { window.__fkShown[e.target.id] = e.detail; });
document.addEventListener('fk:clear', (e) => { delete window.__fkShown[e.target.id]; });"""


def open_page(b, route, **ctx):
    c = b.browser.new_context(**ctx)
    pg = c.new_page()
    pg.on("pageerror", lambda e: b.errors.append(f"{pg.url}: {e}"))
    pg.on("console", lambda m: b.errors.append(f"{pg.url}: {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
    pg.add_init_script(LISTEN)
    pg.goto(BASE + route)
    pg.wait_for_load_state("networkidle")
    return c, pg


# ---------- the mark in hand, and where it lies ----------
PHONE = dict(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2)

LOOK = """
  const on = (window.__fkShown || {})[root.id] || null, tip = own('.fk-tip')[0], bar = own('.fk-steps')[0];
  if (!on || !tip || tip.hidden) return null;
  const can = (way) => { const k = bar && !bar.hidden ? bar.querySelector('[data-fk-step="' + way + '"]') : null; return !!k && k.getAttribute('aria-disabled') !== 'true'; };
  const plot = on.closest('.fk-plot'), sibs = marks().filter((m) => !plot || m.closest('.fk-plot') === plot);
  const s = sight(on), t = tip.getBoundingClientRect(), link = own('.fk-tip-a').filter(seen)[0];
  const out = { name: name(on), flaws: s.flaws, big: s.big, at: sibs.indexOf(on), of: sibs.length, y: Math.round(scrollY),
    open: tip.classList.contains('fk-open'), next: can('1'), prev: can('-1'), sticky: getComputedStyle(tip).position === 'sticky', lift: 0, room: 0, link: null };
  if (link) { const q = link.getBoundingClientRect(); out.link = [Math.round(q.height), q.top >= t.top - 0.5 && q.bottom <= t.bottom + 0.5]; }
  if (out.sticky) {
    // how far the readout is held above its own place under the plot, and how far the mark is from the top of the band
    tip.style.position = 'static';
    out.lift = tip.getBoundingClientRect().top - t.top;
    tip.style.position = '';
    out.room = frame(on)[1] - s.roof;
  }
  return out;"""

# the page has come to rest: the same place for eight frames running
STILL = """() => new Promise((done) => { let y = scrollY, n = 0;
  const tick = () => { if (scrollY === y) n += 1; else { y = scrollY; n = 0; } if (n >= 8) done(Math.round(y)); else requestAnimationFrame(tick); };
  requestAnimationFrame(tick); })"""

GROUP = "const ps = own('.fk-plot').filter((p) => seen(p) && marks().some((m) => p.contains(m)));"

tally = {"plots": 0, "steps": 0, "moves": 0, "rested": 0, "placed": 0, "choice": 0, "keys": 0}


def look(pg, rid):
    return ask(pg, rid, LOOK)


def press(pg, rid, way):
    """Tap Previous or Next, and wait until the figure names another mark."""
    pg.evaluate("(id) => { window.__fkWas = (window.__fkShown || {})[id] || null; }", rid)
    pg.locator(f"[id='{rid}'] .fk-step[data-fk-step='{way}']").tap()
    try:
        pg.wait_for_function("(id) => ((window.__fkShown || {})[id] || null) !== window.__fkWas", arg=rid, timeout=4000)
    except Late:
        return False
    return True


def flawed(steps):
    return [f"{x['name']}: {', '.join(x['flaws'])}" for x in steps if x["flaws"]]


def walk(route, pg, r, calm, cap=None):
    """A finger: tap the first mark of each plot, then Next to the last mark and Previous back to the first.
    After every step the mark the figure names lies whole in the free band of the screen: inside what is
    visible, and under neither the readout, the step bar nor a bar stuck to the top. Under reduced motion the
    page gets there at once; with motion on, the mark is read once the page has come to rest."""
    rid = r["id"]
    tag = f"{route} #{rid} on a phone" + (", reduced motion" if calm else ", the page gliding")
    groups = ask(pg, rid, GROUP + "return ps.length ? ps.map((p) => marks().filter((m) => p.contains(m)).length) : [marks().length];")
    for g, n in enumerate(groups):
        if not n:
            print(f"note: {tag}: no marks on screen at 390; nothing to step through")
            continue
        where = tag + (f", plot {g + 1}" if len(groups) > 1 else "")
        pt = ask(pg, rid, GROUP + "return pointFor(ps.length ? marks().filter((m) => ps[a.g].contains(m))[0] : marks()[0]);", g=g)
        check(pt is not None, f"{where}: a finger can reach the first mark")
        y0 = pg.evaluate("Math.round(scrollY)")
        pg.touchscreen.tap(*pt)
        try:
            pg.wait_for_function("(id) => !!(window.__fkShown || {})[id]", arg=rid, timeout=4000)
        except Late:
            pass
        if not calm:
            pg.evaluate(STILL)
        s = look(pg, rid)
        check(s is not None and s["open"] and s["at"] == 0 and s["of"] == n, f"{where}: a tap pins the first of {n} marks")
        fwd, back, glides, timed = [s], [], [], 0
        if calm and s["y"] != y0:
            settle(pg, 160)
            timed += 1
            if pg.evaluate("Math.round(scrollY)") != s["y"]:
                glides.append(s["name"])

        if calm and g == 0:
            # the docked bar: the page's ground and a hairline, as wide as the readout and right under it
            d = ask(pg, rid, """const tip = own('.fk-tip')[0], bar = own('.fk-steps').filter((k) => !k.hidden && seen(k))[0];
              const size = (sel) => own(sel).filter(seen).map((k) => Math.round(k.getBoundingClientRect().height));
              const out = { sticky: getComputedStyle(tip).position === 'sticky', bar: !!bar, key: size('.fk-key'), step: size('.fk-step'),
                small: own('.fk-tip, .fk-step, .fk-swipe, .fk-key').filter((k) => parseFloat(getComputedStyle(k).fontSize) < 11).map((k) => k.className) };
              if (!bar) return out;
              const probe = document.createElement('i');
              probe.style.cssText = 'position:absolute;visibility:hidden;background-color:var(--fk-band);border-top:1px solid var(--fk-line)';
              bar.parentElement.appendChild(probe);
              const want = getComputedStyle(probe), has = getComputedStyle(bar);
              Object.assign(out, { dock: bar.classList.contains('fk-dock'), ground: has.backgroundColor, band: want.backgroundColor,
                rule: has.borderTopStyle + ' ' + parseFloat(has.borderTopWidth) + ' ' + has.borderTopColor, line: 'solid 1 ' + want.borderTopColor });
              probe.remove();
              const t = tip.getBoundingClientRect(), k = bar.getBoundingClientRect();
              out.span = Math.max(Math.abs(t.left - k.left), Math.abs(t.right - k.right));
              out.foot = k.bottom >= document.documentElement.clientHeight - 1;
              out.gap = k.top - t.bottom;
              return out;""")
            check(d["small"] == [], f"{where}: the readout, its bar and the legend keys are lettered at 11px or more" + (f": {d['small']}" if d["small"] else ""))
            if d["key"]:
                check(min(d["key"]) >= 44, f"{where}: legend keys are 44px high or more under a finger ({sorted(set(d['key']))})")
            if d["bar"]:
                check(min(d["step"]) >= 44, f"{where}: Previous and Next are 44px high or more ({sorted(set(d['step']))})")
                check(d["dock"] == d["sticky"], f"{where}: the step bar is docked exactly when the readout keeps to the foot of the screen")
                if d["dock"]:
                    solid = d["ground"].startswith("rgb(")
                    check(solid and d["ground"] == d["band"], f"{where}: the docked bar is filled with the ground colour, so the figure does not show through it ({d['ground']})")
                    check(d["rule"] == d["line"], f"{where}: and it is ruled off from the figure by a hairline ({d['rule']})")
                    check(d["span"] <= 1, f"{where}: and it is as wide as the readout ({d['span']:.1f}px apart)")
                    if d["foot"] and s["lift"] > 1:
                        check(abs(d["gap"]) <= 1, f"{where}: the readout stands on the bar, with nothing of the figure between them ({d['gap']:.1f}px)")

            # a mark the page brings under a resting pointer has not been pointed at
            if s["y"] != y0 and n > 1:
                seq = []
                for kind, dx in (("pointerover", 0), ("pointermove", 6), ("pointerout", 6)):
                    ask(pg, rid, GROUP + """const m = (ps.length ? marks().filter((m) => ps[0].contains(m)) : marks())[1];
                      m.dispatchEvent(new PointerEvent(a.kind, { bubbles: true, pointerType: 'mouse', clientX: a.x + a.dx, clientY: a.y + a.dx }));""",
                        kind=kind, x=pt[0], y=pt[1], dx=dx)
                    q = look(pg, rid)
                    seq.append((q["at"], q["open"]) if q else None)
                check(seq[0] == (0, True), f"{where}: the page moved, not the pointer: a mark that arrives under the place of the tap is not read ({seq[0]})")
                check(seq[1] == (1, False) and seq[2] == (0, True), f"{where}: a pointer that then moves reads the mark it is on, and the pinned one returns when it leaves ({seq[1:]})")
                tally["rested"] += 1

        for way, got in (("1", fwd), ("-1", back)):
            k = 0
            while s[("next" if way == "1" else "prev")] and (cap is None or k < cap):
                y = s["y"]
                moved = press(pg, rid, way)
                if not calm:
                    pg.evaluate(STILL)
                q = look(pg, rid)
                if not (moved and q):
                    check(False, f"{where}: {'Next' if way == '1' else 'Previous'} shows another mark after {s['name']!r}")
                s = q
                got.append(s)
                k += 1
                if s["y"] != y:
                    tally["moves"] += 1
                    if calm and timed < 3:
                        settle(pg, 160)
                        timed += 1
                        if pg.evaluate("Math.round(scrollY)") != s["y"]:
                            glides.append(s["name"])
            bad = flawed(got)
            if way == "1":
                check(bad == [], f"{where}: the tapped mark and every mark Next shows lie whole in the free band of the screen, under neither the readout, the step bar nor the top bar ({len(got)} of {n})" + (f": {bad[:5]}" if bad else ""))
                if cap is None:
                    check(len(got) == n and s["at"] == n - 1, f"{where}: Next reaches the last of the {n} marks")
            elif got:
                check(bad == [], f"{where}: and so does every mark Previous shows ({len(got)})" + (f": {bad[:5]}" if bad else ""))
                if cap is None:
                    check(len(got) == n - 1 and s["at"] == 0, f"{where}: Previous returns to the first mark")
        steps = fwd + back
        check(all(x["open"] for x in steps), f"{where}: the readout stays pinned through all {len(steps)} steps")
        if any(x["big"] for x in steps):
            print(f"note: {where}: a mark is bigger than the free band of the screen; it shows from where it starts")
        if calm:
            check(glides == [], f"{where}: under reduced motion the page is at the mark at once" + (f": still moving after {glides}" if glides else ""))
            # QB-12: the readout and its bar rest under the plot, not on it, wherever the mark leaves room for that
            held = [x for x in steps if x["sticky"] and x["lift"] > 1]
            wrong = [f"{x['name']}: held {x['lift']:.0f}px above its place, {x['room'] - 8:.0f}px to spare" for x in held if x["lift"] <= x["room"] - 10]
            check(wrong == [], f"{where}: the readout and its bar stand on the plot only where the mark leaves the page no room to bring them under it ({len(held)} of {len(steps)} steps)" + (f": {wrong[:5]}" if wrong else ""))
            links = [x["link"] for x in steps if x["link"]]
            if links:
                check(all(h >= 44 and inside for h, inside in links), f"{where}: the readout's link is a 44px target inside the readout ({sorted(set(h for h, _ in links))})")
        tally["plots"] += 1
        tally["steps"] += len(steps)
        pg.keyboard.press("Escape")
        settle(pg, 60)


def in_view(pg, rid):
    """The mark the keyboard reads and its readout: are they on screen, under what is stuck to its top?"""
    return ask(pg, rid, """
      const on = (window.__fkShown || {})[root.id] || null, tip = own('.fk-tip')[0];
      if (!on || !tip || tip.hidden) return null;
      const t = rect(tip), f = frame(on), top = sight(on).roof, vh = document.documentElement.clientHeight;
      return { name: name(on), mark: f[1] >= top - 1 && f[3] <= vh + 1, tip: t[1] >= top - 1 && t[3] <= vh + 1,
        fits: Math.max(t[3], f[3]) - Math.min(t[1], f[1]) <= vh - top - 16, tall: f[3] - f[1] > vh - top - 16,
        at: [top, vh, f[1], f[3], t[1], t[3]].map(Math.round) };""")


def arrive(pg, rid, down):
    """Leave the plot (or the roving mark) for the tab stop beside it, put the page so that only the edge of the
    plot is on screen (at the foot of the screen on the way down, under the top bar on the way back up), and
    come back with the keyboard. The browser brings the focused box into view; the mark and its readout are
    the kit's to show."""
    away, back = ("Shift+Tab", "Tab") if down else ("Tab", "Shift+Tab")
    ask(pg, rid, "window.__fkHome = document.activeElement;")
    pg.keyboard.press(away)
    ask(pg, rid, """const q = window.__fkHome.getBoundingClientRect(), vh = document.documentElement.clientHeight, part = Math.min(120, q.height / 2);
      scrollBy({ top: a.down ? q.top - (vh - part) : q.bottom - (60 + part), behavior: 'instant' });""", down=down)
    settle(pg, 60)
    pg.keyboard.press(back)
    settle(pg, 120)
    if not ask(pg, rid, "return document.activeElement === window.__fkHome;"):
        return False
    return in_view(pg, rid)


def off_screen(how, v):
    """What of a keyboard reading is not on screen. A mark and readout that cannot both fit owe the mark only."""
    if v is False:
        return [f"{how}: the keyboard did not come back to the plot it left"]
    if v is None:
        return [f"{how}: no readout"]
    out = []
    if not v["mark"] and not v["tall"]:
        out.append(f"{how}: the mark {v['name']!r} is off screen {v['at']}")
    if not v["tip"] and v["fits"]:
        out.append(f"{how}: the readout of {v['name']!r} is off screen {v['at']}")
    return out


def placement(route, pg, r):
    """QB-13, with a mouse at 1280: the floating readout never lies on the mark it reads, and it stands where it
    covers the fewest other marks: no more than the best of the four plain places beside the mark."""
    rid = r["id"]
    tag = f"{route} #{rid}"
    n = len(marks(pg, rid))
    unread, own_mark, worse, cut, fixed, read, choice = [], [], [], [], 0, 0, 0
    for i in range(n):
        pg.mouse.move(2, 2)
        pt = point(pg, rid, i)
        if not pt:
            unread.append(i)
            continue
        pg.mouse.move(*pt)
        try:
            pg.wait_for_function("([id, i]) => { const r = document.getElementById(id), on = (window.__fkShown || {})[id]; return !!on && on === Array.from(r.querySelectorAll('[data-tip]')).filter((m) => m.closest('[data-fk]') === r && (m.getBoundingClientRect().width > 0 || m.getBoundingClientRect().height > 0))[i]; }",
                                 arg=[rid, i], timeout=2000)
        except Late:
            unread.append(i)
            continue
        got = ask(pg, rid, """
          const on = marks()[a.i], tip = own('.fk-tip')[0];
          if (getComputedStyle(tip).position !== 'absolute') return { fixed: true, set: tip.style.left + tip.style.top };
          const t = tip.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight, gap = 8;
          const here = [t.left, t.top, t.left + w, t.top + h];
          const plot = on.closest('.fk-plot'), lim = (plot || root).getBoundingClientRect(), host = (tip.offsetParent || root).getBoundingClientRect();
          const b = hull(parts(on));
          const others = marks().filter((m) => m !== on && (!plot || m.closest('.fk-plot') === plot)).map(ink);
          const count = (c) => others.filter((qs) => qs.some((q) => meet(c, q, 0.5))).length;
          const vw = document.documentElement.clientWidth, vh = document.documentElement.clientHeight, roof = sight(on).roof;
          const whole = (c) => c[1] >= roof && c[3] <= vh && c[0] >= 0 && c[2] <= vw;
          const out = { name: name(on), self: parts(on).some((q) => meet(here, q, 0.5)), n: count(here), best: null, whole: whole(here) };
          if (on.getAttribute('data-tip-at') === 'below') return out;
          // the four plain places, as the kit lays them: 8px off the mark, inside the plot's box, on a whole pixel
          const ox = t.left - parseFloat(tip.style.left), oy = t.top - parseFloat(tip.style.top);
          const inX = (v) => Math.max(0, Math.min(v - host.left, host.width - w));
          const inY = (v) => Math.max(lim.top - host.top, Math.min(v - host.top, lim.bottom - host.top - h));
          const cx = inX((b[0] + b[2]) / 2 - w / 2), above = b[1] - host.top - h - gap, under = b[3] - host.top + gap;
          const right = b[2] - host.left + gap, left = b[0] - host.left - w - gap, mid = inY(b[1]);
          const spots = [];
          if (above >= lim.top - host.top) spots.push([cx, above]);
          if (h <= lim.height) { if (right + w <= host.width) spots.push([right, mid]); if (left >= 0) spots.push([left, mid]); }
          if (under + h <= lim.bottom - host.top) spots.push([cx, under]);
          const boxes = spots.map(([x, y]) => [ox + Math.round(x), oy + Math.round(y)]).map(([x, y]) => [x, y, x + w, y + h]).filter(whole);
          if (boxes.length) out.best = Math.min(...boxes.map(count));
          return out;""", i=i)
        if got.get("fixed"):
            fixed += 1
            if got["set"]:
                own_mark.append(f"mark {i}: left/top set on a readout that does not float")
            continue
        read += 1
        if got["self"]:
            own_mark.append(got["name"])
        if got["best"] is not None:
            choice += 1
            if got["n"] > got["best"]:
                worse.append(f"{got['name']}: covers {got['n']}, a plain place covers {got['best']}")
            if not got["whole"]:
                cut.append(got["name"])
    pg.mouse.move(2, 2)
    check(unread == [], f"{tag}: pointing at each of the {n} marks reads it" + (f": not marks {unread[:8]}" if unread else ""))
    if fixed:
        check(own_mark == [] and read == 0, f"{tag}: a readout with a place of its own in the page is left there ({fixed} marks)" + (f": {own_mark[:4]}" if own_mark else ""))
        return
    check(own_mark == [], f"{tag}: the floating readout never lies on the mark it reads ({read} marks)" + (f": {own_mark[:6]}" if own_mark else ""))
    check(worse == [], f"{tag}: the readout stands where it covers the fewest other marks: never more than the best plain place above, right, left or below ({choice} of {read} marks had such a place)" + (f": {worse[:6]}" if worse else ""))
    check(cut == [], f"{tag}: and it is whole on the screen whenever one of those places is" + (f": {cut[:6]}" if cut else ""))
    tally["placed"] += read
    tally["choice"] += choice


def other_engine(b, engine, pages):
    """The tap that pins must hold in an engine that sends a mouse's events after a finger's (WebKit does, at
    the place of the tap, after the page has moved under it)."""
    br = getattr(b._p, engine).launch()
    try:
        for route, found in pages.items():
            c = br.new_context(reduced_motion="reduce", **PHONE)
            pg = c.new_page()
            pg.on("pageerror", lambda e: b.errors.append(f"{engine} {pg.url}: {e}"))
            pg.add_init_script(LISTEN)
            pg.goto(BASE + route)
            pg.wait_for_load_state("networkidle")
            for r in found:
                rid = r["id"]
                tag = f"{route} #{rid} on a phone, {engine}"
                pt = point(pg, rid, 0)
                check(pt is not None, f"{tag}: a finger can reach the first mark")
                pg.touchscreen.tap(*pt)
                settle(pg, 350)  # the late events have come by now
                steps = [look(pg, rid)]
                for _ in range(2):
                    if not (steps[-1] and steps[-1]["next"] and press(pg, rid, "1")):
                        break
                    settle(pg, 250)
                    steps.append(look(pg, rid))
                ok = all(x is not None and x["open"] for x in steps) and [x["at"] for x in steps] == list(range(len(steps)))
                check(ok, f"{tag}: the tapped mark stays pinned, and Next goes on from it ({[(x['at'], x['open']) if x else None for x in steps]})")
                bad = flawed(steps)
                check(bad == [], f"{tag}: the {len(steps)} marks shown lie whole in the free band of the screen" + (f": {bad}" if bad else ""))
                pg.keyboard.press("Escape")
                settle(pg, 60)
            c.close()
    finally:
        br.close()


def desktop(route, pg, r):
    rid, mode = r["id"], r["mode"]
    tag = f"{route} #{rid}"
    s = state(pg, rid)
    check(s["tips"] <= 1 and s["hidden"], f"{tag}: one readout at most, hidden at rest")
    check(s["attrs"] is None or s["attrs"] == [f"{rid}-tip", "status", "polite"], f"{tag}: the readout is #{rid}-tip, a polite status ({s['attrs']})")
    check(ask(pg, rid, "return own('[data-tip] title').length;") == 0, f"{tag}: the script takes the <title> fallbacks out of the marks")
    check(ask(pg, rid, "return own('.fk-hint').filter((h) => h.hidden || !seen(h)).length;") == 0, f"{tag}: the hint shows once the script runs")
    ms = marks(pg, rid)
    check(len(ms) >= 1, f"{tag}: has marks on screen ({len(ms)})")
    lost = unreachable(pg, rid)
    check(lost == [], f"{tag}: the pointer can reach every one of the {len(ms)} marks" + (f": {lost[:6]}" if lost else ""))

    # pointer: the readout carries the mark's own words, and Escape lets go
    pg.mouse.move(*point(pg, rid, 0))
    settle(pg)
    s = state(pg, rid)
    check(not s["hidden"] and ms[0]["tip"] in s["text"] and s["w"] > 0 and s["h"] > 0,
          f"{tag}: pointing at the first mark shows its readout ({s['text'][:60]!r})")
    check(s["active"] and s["lit"] and s["on"] == ms[0]["tip"], f"{tag}: the mark in hand is lit, and fk:show names it")
    check(s["wide"] <= 0, f"{tag}: the readout does not widen the page ({s['wide']}px)")
    pg.keyboard.press("Escape")
    check(state(pg, rid)["hidden"], f"{tag}: Escape hides the readout")

    # a mouse click pins a mark that links nowhere; a click elsewhere lets go
    free = next((i for i, m in enumerate(ms) if not m["href"]), None)
    title = pg.locator(f"[id='{rid}'] .fig-title").first
    if mode == "read" and free is not None:
        pg.mouse.click(*point(pg, rid, free))
        pg.mouse.move(2, 2)
        settle(pg)
        s = state(pg, rid)
        check(not s["hidden"] and s["open"] and ms[free]["tip"] in s["text"], f"{tag}: a click pins the readout, and it stays when the pointer leaves")
        if title.count():
            title.click()
        else:
            pg.keyboard.press("Escape")
        check(state(pg, rid)["hidden"], f"{tag}: a click elsewhere lets the pinned readout go")
    pg.mouse.move(2, 2)

    # legend: a label dims the other series while it is pointed at; a key locks until Escape
    labels = ask(pg, rid, "return own('label[data-series]').filter(seen).length;")
    kinds = ask(pg, rid, "return new Set(own('[data-series]').map((n) => n.getAttribute('data-series'))).size;")
    if labels and kinds > 1:
        pg.mouse.move(*ask(pg, rid, """const l = own('label[data-series]').filter(seen)[0]; l.scrollIntoView({ block: 'center', behavior: 'instant' });
            const q = l.getBoundingClientRect(); return [q.left + q.width / 2, q.top + q.height / 2];"""))
        settle(pg)
        check(state(pg, rid)["dim"] > 0, f"{tag}: pointing at a series label dims the other series")
        pg.mouse.move(2, 2)
        settle(pg)
        check(state(pg, rid)["dim"] == 0, f"{tag}: and they return when the pointer leaves")
    key = pg.locator(f"[id='{rid}'] .fk-key[data-series]").first
    if key.count() and key.is_visible():
        key.click()
        check(key.get_attribute("aria-pressed") == "true" and (kinds < 2 or state(pg, rid)["dim"] > 0), f"{tag}: a legend key locks its series")
        pg.keyboard.press("Escape")
        check(key.get_attribute("aria-pressed") == "false" and state(pg, rid)["dim"] == 0, f"{tag}: Escape releases the locked key")
        pg.mouse.move(2, 2)

    # keyboard: Tab reaches the figure's marks once, the arrow keys do the rest
    check(by_keyboard(pg, rid, "first"), f"{tag}: has something to Tab to")
    stops = []
    for _ in range(120):
        s = state(pg, rid)
        if s["focus"] is None:
            break
        stops.append(s)
        pg.keyboard.press("Tab")
    order = [s["focus"] for s in stops]
    plots = ask(pg, rid, "return own('.fk-plot').filter(seen).length;")
    if mode == "read":
        named = ask(pg, rid, "return own('.fk-plot').filter(seen).every((p) => p.getAttribute('tabindex') === '0' && !!(p.getAttribute('aria-label') || p.getAttribute('aria-labelledby')));")
        check(plots >= 1 and named, f"{tag}: the plot is a named tab stop")
        check(order.count("plot") == plots and "mark" not in order, f"{tag}: Tab reaches the plot once, and never a mark ({order})")
        check(all(not s["hidden"] for s in stops if s["focus"] == "plot"), f"{tag}: the plot shows a mark as soon as the keyboard reaches it")
        check(by_keyboard(pg, rid, "plot") and state(pg, rid)["focus"] == "plot", f"{tag}: the keyboard is on the plot")
    else:
        check(order.count("mark") == 1 and all(s["zero"] == 1 for s in stops), f"{tag}: exactly one mark is in the tab order ({order})")
        check(by_keyboard(pg, rid, "mark") and state(pg, rid)["focus"] == "mark", f"{tag}: the keyboard is on the roving mark")
    # QB-28: what the keyboard reads is on screen, the readout with its mark, however the figure was reached
    lost = off_screen("Tab", in_view(pg, rid))
    pg.keyboard.press("Tab")
    pg.keyboard.press("Shift+Tab")
    lost += off_screen("Shift+Tab", in_view(pg, rid))
    lost += off_screen("Tab onto a plot at the foot of the screen", arrive(pg, rid, True))
    lost += off_screen("Shift+Tab onto a plot at the head of the screen", arrive(pg, rid, False))
    pg.keyboard.press("Home")
    first = state(pg, rid)
    check(not first["hidden"] and first["at"] == 0 and first["on"] in first["text"], f"{tag}: Home reads the first mark ({first['on']!r})")
    lost += off_screen("Home", in_view(pg, rid))
    if first["of"] > 1:
        pg.keyboard.press("ArrowRight")
        nxt = state(pg, rid)
        check(nxt["at"] == 1 and nxt["on"] in nxt["text"] and (nxt["text"] != first["text"] or nxt["on"] == first["on"]),
              f"{tag}: ArrowRight moves the readout to the next mark ({nxt['on']!r})")
        pg.keyboard.press("End")
        last = state(pg, rid)
        check(last["at"] == last["of"] - 1 and last["on"] in last["text"], f"{tag}: End reads the last of {last['of']} marks ({last['on']!r})")
        check(last["zero"] == (1 if mode == "rove" else 0), f"{tag}: the tab order still holds {'one mark' if mode == 'rove' else 'no mark'}")
        lost += off_screen("End", in_view(pg, rid))
        pg.keyboard.press("Home")
        for i in range(1, first["of"]):
            pg.keyboard.press("ArrowRight")
            lost += off_screen(f"ArrowRight {i}", in_view(pg, rid))
        tally["keys"] += first["of"] + 4
    else:
        print(f"note: {tag}: one mark only, nothing for the arrow keys to step to")
    check(lost == [], f"{tag}: the keyboard keeps the mark it reads and its readout on the screen, under the top bar: arriving with Tab and with Shift+Tab (also onto a plot that is only half on screen), and on Home, End and each of {max(first['of'] - 1, 0)} arrow steps" + (f": {lost[:5]}" if lost else ""))
    pg.keyboard.press("Escape")
    check(state(pg, rid)["hidden"], f"{tag}: Escape hides the keyboard readout")
    pg.evaluate("document.activeElement && document.activeElement.blur()")

    # what the kit and FigureFrame draw around the plot
    f = ask(pg, rid, """const wraps = own('.fig-table .tablewrap');
      return { frame: root.matches('figure.fig'), live: root.classList.contains('fig--live'), badges: own('.fig-live').length,
        small: own('.fig-live, .fk-key, .fk-tip').filter((n) => parseFloat(getComputedStyle(n).fontSize) < 11).map((n) => n.className + ' ' + getComputedStyle(n).fontSize),
        keys: own('.fk-key').filter(seen).map((n) => Math.round(n.getBoundingClientRect().height)), wraps: wraps.length,
        bare: wraps.filter((w) => w.getAttribute('tabindex') !== '0' || w.getAttribute('role') !== 'region' || !squash(w.getAttribute('aria-label'))).length };""")
    check(f["small"] == [], f"{tag}: the badge, the legend keys and the readout are lettered at 11px or more" + (f": {f['small']}" if f["small"] else ""))
    if f["keys"]:
        check(min(f["keys"]) >= 40, f"{tag}: legend keys are 40px high or more ({sorted(set(f['keys']))})")
    if f["frame"]:
        check(f["badges"] == (1 if f["live"] else 0), f"{tag}: FigureFrame shows one Interactive badge on a figure it marks as interactive, and none on any other ({f['badges']})")
    if f["wraps"]:
        check(f["bare"] == 0, f"{tag}: each of its {f['wraps']} data tables scrolls inside a named region the keyboard can reach")

    reconcile(tag, pg, rid)
    shapes = geometry(pg, rid)
    if shapes:
        check_geometry(f"{tag} at 1280", shapes)
    return len(shapes)


def phone(route, pg, r):
    rid = r["id"]
    tag = f"{route} #{rid} on a phone"
    ms = marks(pg, rid)
    check(len(ms) >= 1, f"{tag}: has marks on screen ({len(ms)})")
    lost = unreachable(pg, rid)
    check(lost == [], f"{tag}: a finger can reach every one of the {len(ms)} marks" + (f": {lost[:6]}" if lost else ""))
    before = pg.url
    pg.touchscreen.tap(*point(pg, rid, 0))
    settle(pg, 250)
    s = state(pg, rid)
    check(pg.url == before, f"{tag}: a tap reads, it does not navigate")
    check(not s["hidden"] and ms[0]["tip"] in s["text"] and s["open"], f"{tag}: a tap pins the readout ({s['text'][:60]!r})")
    check(s["fixed"] != "absolute", f"{tag}: the readout is a block under the plot, not a floating box ({s['fixed']})")
    check(s["wide"] <= 0, f"{tag}: the readout does not widen the page ({s['wide']}px)")
    # thin marks are small targets: the pinned readout carries full-size Previous and Next buttons
    held = pg.evaluate("""(id) => {
      const r = document.getElementById(id), on = r.querySelector('[data-tip].fk-on'), plot = on && on.closest('.fk-plot');
      const n = plot ? Array.from(plot.querySelectorAll('[data-tip]')).filter((m) => m.closest('[data-fk]') === r && m.getClientRects().length).length : 0;
      const bar = r.querySelector('.fk-steps');
      const bs = bar && !bar.hidden ? Array.from(bar.querySelectorAll('.fk-step')).map((b) => { const q = b.getBoundingClientRect(); return [Math.round(q.width), Math.round(q.height), b.getAttribute('aria-disabled')]; }) : [];
      return { n, bs };
    }""", rid)
    if held["n"] >= 2:
        check(len(held["bs"]) == 2 and all(w >= 44 and h >= 44 for w, h, _ in held["bs"]),
              f"{tag}: the pinned readout offers Previous and Next, 44px or more ({held['bs']})")
        if len(held["bs"]) == 2 and held["bs"][1][2] != "true":
            pg.locator(f"[id='{rid}'] .fk-step[data-fk-step='1']").tap()
            settle(pg, 250)
            s2 = state(pg, rid)
            check(not s2["hidden"] and s2["open"] and s2["text"] != s["text"] and pg.url == before,
                  f"{tag}: Next reads the neighbouring mark ({s2['text'][:50]!r})")
    title = pg.locator(f"[id='{rid}'] .fig-title").first
    if title.count():
        title.tap()
        settle(pg, 250)
        check(state(pg, rid)["hidden"] and pg.url == before, f"{tag}: a tap elsewhere lets it go")
    shapes = geometry(pg, rid)
    if shapes:
        check_geometry(f"{tag} at 390", shapes)
    return len(shapes)


# ---------- the knowledge-base pass (25 Dec): the hint's room, what a button answers, the caption's measure ----------
kb = {"hints": 0, "steps": 0, "hovers": 0, "keys": 0, "caps": 0, "pairs": 0, "solos": 0, "short": 0, "cut": 0, "own": 0, "tops": 0, "lines": 0, "over": 0}

ROOM = """() => ({ kit: document.documentElement.getAttribute('data-figkit'),
  figs: Object.fromEntries(Array.from(document.querySelectorAll('[data-fk]')).map((r) => {
    const hs = Array.from(r.querySelectorAll('.fk-hint')).filter((h) => h.closest('[data-fk]') === r);
    const boxed = (h) => { const q = h.getBoundingClientRect(); return q.width > 0 && q.height > 0; };
    return [r.id, { h: r.getBoundingClientRect().height, hints: hs.length, boxed: hs.filter(boxed).length, hidden: hs.filter((h) => h.hidden).length }]; })) })"""


def kit_held_back(browser, route, **ctx):
    """Script allowed, the kit's own script not yet arrived: the page as it is first painted."""
    c = browser.new_context(**ctx)
    pg = c.new_page()
    pg.route("**/*", lambda q: q.abort() if q.request.resource_type == "script" and "figkit" in q.request.url.lower() else q.fallback())
    pg.goto(BASE + route)
    pg.wait_for_load_state("networkidle")
    return c, pg


def hint_room(b, route, found):
    """Where script is allowed the hint has its room before the kit's script arrives, so the figure is as high
    at first paint as it is once the script has run. (Without script it stays out of the page: the check above.)"""
    for vp in ({"width": 1280, "height": 900}, {"width": 390, "height": 844}):
        c, pg = kit_held_back(b.browser, route, viewport=vp)
        early = pg.evaluate(ROOM)
        c.close()
        c, pg = open_page(b, route, viewport=vp)
        late = pg.evaluate(ROOM)
        c.close()
        check(early["kit"] is None and late["kit"] == "1", f"{route} at {vp['width']}: read once with the kit's script held back and once after it has run")
        for r in found:
            e, l = early["figs"][r["id"]], late["figs"][r["id"]]
            if not l["hints"]:
                continue
            tag = f"{route} #{r['id']} at {vp['width']}"
            check(e["hidden"] == e["hints"] and e["boxed"] == l["boxed"] == l["hints"],
                  f"{tag}: the hint has its room before the kit's script arrives ({e['boxed']} of {e['hints']}, still marked hidden)")
            check(abs(e["h"] - l["h"]) <= 0.5, f"{tag}: the figure is as high before the kit's script as after it ({e['h']:.1f}px, {l['h']:.1f}px)")
            kb["hints"] += 1


def hint_in(b, engine, pages):
    """The hint's room rests on a media feature (scripting). A second engine has to read it the same way:
    there before the kit's script where script is allowed, absent where it is not."""
    br = getattr(b._p, engine).launch()
    try:
        for route, found in pages.items():
            c, pg = kit_held_back(br, route, viewport={"width": 1280, "height": 900})
            early = pg.evaluate(ROOM)
            c.close()
            c = br.new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False)
            pg = c.new_page()
            pg.goto(BASE + route)
            pg.wait_for_load_state("networkidle")
            off = pg.evaluate(ROOM)
            c.close()
            for r in found:
                e, o = early["figs"][r["id"]], off["figs"][r["id"]]
                if not e["hints"]:
                    continue
                check(early["kit"] is None and e["boxed"] == e["hints"], f"{route} #{r['id']} in {engine}: the hint has its room before the kit's script arrives")
                check(o["boxed"] == 0, f"{route} #{r['id']} in {engine}, without script: the hint stays hidden")
    finally:
        br.close()


# What a control looks like now: its colours, the contrast of its label on its ground, its box, and whether
# anything about it is set to move.
PAINT = """(n) => { const s = getComputedStyle(n), q = n.getBoundingClientRect();
  const lum = (c) => { const m = c.match(/[\\d.]+/g).map(Number), f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
  const a = lum(s.color), b = lum(s.backgroundColor);
  return { bg: s.backgroundColor, fg: s.color, ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05),
    box: [q.left, q.top, q.width, q.height].map((v) => Math.round(v * 10) / 10),
    moves: s.transitionDuration.split(',').some((d) => parseFloat(d) > 0), turn: s.transform }; }"""

LIVE_STEP = ".fk-steps:not([hidden]) .fk-step:not([aria-disabled='true'])"


def centre(loc):
    q = loc.bounding_box()
    return q["x"] + q["width"] / 2, q["y"] + q["height"] / 2


def still(a, b):
    return a["box"] == b["box"] and not b["moves"] and b["turn"] == "none"


def answer(route, pg, r):
    """Under a finger: Previous and Next answer a press in colour, at once, and nothing moves. The test's mouse
    holds the button down, which a tap cannot do; the page is a phone's all the same (it cannot hover)."""
    rid = r["id"]
    tag = f"{route} #{rid} on a phone"
    pt = point(pg, rid, 0)
    if pt is None:
        return
    pg.touchscreen.tap(*pt)
    settle(pg, 300)
    go = pg.locator(f"[id='{rid}'] {LIVE_STEP}").first
    if not go.count():
        pg.keyboard.press("Escape")
        return  # one mark only: no bar
    go.scroll_into_view_if_needed()
    settle(pg, 200)
    rest = go.evaluate(PAINT)
    pg.mouse.move(*centre(go))
    over = go.evaluate(PAINT)
    pg.mouse.down()
    down = go.evaluate(PAINT)
    pg.mouse.up()
    settle(pg, 300)
    check(not pg.evaluate("matchMedia('(hover: hover)').matches") and over["bg"] == rest["bg"] and over["fg"] == rest["fg"],
          f"{tag}: a pointer that cannot hover leaves a step button as it rests")
    check(down["bg"] != rest["bg"] and down["ratio"] >= 4.5,
          f"{tag}: a step button answers a press with another ground, its label at {down['ratio']:.1f}:1 ({rest['bg']} to {down['bg']})")
    check(still(rest, down), f"{tag}: and nothing about it moves: the same box, no transition, no transform")
    # the button at the end of the series does nothing, and does not answer
    back = pg.locator(f"[id='{rid}'] .fk-steps:not([hidden]) .fk-step[data-fk-step='-1']")
    if back.count() and back.get_attribute("aria-disabled") != "true":
        back.tap()
        settle(pg, 300)
    end = pg.locator(f"[id='{rid}'] .fk-steps:not([hidden]) .fk-step[aria-disabled='true']").first
    if end.count():
        end.scroll_into_view_if_needed()
        settle(pg, 200)
        was = end.evaluate(PAINT)
        pg.mouse.move(*centre(end))
        pg.mouse.down()
        held = end.evaluate(PAINT)
        pg.mouse.up()
        check(held["bg"] == was["bg"] and held["fg"] == was["fg"], f"{tag}: the button at the end of the series does not answer a press")
    pg.keyboard.press("Escape")
    pg.mouse.move(2, 2)
    settle(pg, 100)
    kb["steps"] += 1


def hover(route, pg, r):
    """With a pointer that can hover, at a phone's width: the step button under it takes a tint, colour only."""
    rid = r["id"]
    if r["mode"] != "read":
        return  # a click on a rove mark follows its link
    ms = marks(pg, rid)
    free = next((i for i, m in enumerate(ms) if not m["href"]), None)
    pt = point(pg, rid, free) if free is not None else None
    if pt is None:
        return
    pg.mouse.click(*pt)
    settle(pg, 300)
    go = pg.locator(f"[id='{rid}'] {LIVE_STEP}").first
    if not go.count():
        pg.keyboard.press("Escape")
        return
    go.scroll_into_view_if_needed()
    pg.mouse.move(2, 2)
    settle(pg, 200)
    rest = go.evaluate(PAINT)
    pg.mouse.move(*centre(go))
    over = go.evaluate(PAINT)
    pg.mouse.move(2, 2)
    gone = go.evaluate(PAINT)
    pg.keyboard.press("Escape")
    tag = f"{route} #{rid} at 390 with a mouse"
    check(pg.evaluate("matchMedia('(hover: hover)').matches") and over["bg"] != rest["bg"] and over["ratio"] >= 4.5,
          f"{tag}: a step button under the pointer takes a tint, its label at {over['ratio']:.1f}:1 ({rest['bg']} to {over['bg']})")
    check(still(rest, over) and gone["bg"] == rest["bg"], f"{tag}: nothing about it moves, and the tint goes when the pointer does")
    kb["hovers"] += 1


def key_answer(route, pg, r):
    """A legend key answers the press itself, at rest and held, before its state changes on release."""
    rid = r["id"]
    key = pg.locator(f"[id='{rid}'] .fk-key").first
    if not (key.count() and key.is_visible()):
        return
    tag = f"{route} #{rid}"
    key.scroll_into_view_if_needed()
    pg.mouse.move(2, 2)
    settle(pg, 300)
    turns = []
    for _ in range(2):
        was = key.get_attribute("aria-pressed")
        rest = key.evaluate(PAINT)
        pg.mouse.move(*centre(key))
        pg.mouse.down()
        down = key.evaluate(PAINT)
        pg.mouse.up()
        pg.mouse.move(2, 2)
        settle(pg, 300)  # its colours have eased back by now
        turns.append((was, rest, down))
    pg.keyboard.press("Escape")
    settle(pg, 300)
    for was, rest, down in turns:
        what = "a held legend key" if was == "true" else "a legend key at rest"
        check(down["bg"] != rest["bg"] and down["ratio"] >= 4.5,
              f"{tag}: {what} answers a press with another ground, its label at {down['ratio']:.1f}:1 ({rest['bg']} to {down['bg']})")
        check(still(rest, down), f"{tag}: and nothing about it moves while it is down: the same box, no transition, no transform")
    kb["keys"] += 1


# A phone held sideways: the pinned readout leaves its mark room.
SHORT = dict(viewport={"width": 844, "height": 390}, has_touch=True, is_mobile=True, device_scale_factor=2)

LONGEST = """const ms = marks(), len = (m) => ['data-tip', 'data-tip-v', 'data-tip-n'].reduce((n, k) => n + (m.getAttribute(k) || '').length, 0);
  let best = -1; ms.forEach((m, i) => { if (best < 0 || len(m) > len(ms[best])) best = i; });
  return best;"""

CUT = """const tip = own('.fk-tip')[0];
  if (!tip || tip.hidden) return null;
  const q = tip.getBoundingClientRect(), cs = getComputedStyle(tip), last = tip.lastElementChild;
  const out = { h: q.height, sticky: cs.position === 'sticky', open: tip.classList.contains('fk-open'), flow: cs.overflowY,
    full: tip.scrollHeight, shown: tip.clientHeight, vh: document.documentElement.clientHeight,
    rem: parseFloat(getComputedStyle(document.documentElement).fontSize), end: null };
  if (last && out.full > out.shown + 1) {
    // a finger drags the readout to its end: its last line is then inside the readout's box
    tip.scrollTop = tip.scrollHeight;
    out.end = tip.scrollTop > 0 && last.getBoundingClientRect().bottom <= q.bottom + 0.5;
    tip.scrollTop = 0;
  }
  return out;"""


def short(route, pg, r):
    """A finger on a short screen (844 by 390): the mark with the longest readout is tapped. The pinned readout
    that keeps to the foot of the screen leaves the step bar's 60px and a band of 12rem above itself, the
    tapped mark lies whole in what is free, and what the readout cuts off can be scrolled to."""
    rid = r["id"]
    tag = f"{route} #{rid} on a short screen (844 by 390, a finger)"
    i = ask(pg, rid, LONGEST)
    pt = point(pg, rid, i) if i is not None and i >= 0 else None
    if pt is None:
        return
    pg.touchscreen.tap(*pt)
    try:
        pg.wait_for_function("(id) => !!(window.__fkShown || {})[id]", arg=rid, timeout=4000)
    except Late:
        check(False, f"{tag}: a tap shows the readout")
        return
    settle(pg, 300)
    d, s = ask(pg, rid, CUT), look(pg, rid)
    if d and s and d["sticky"]:
        room = max(5 * d["rem"], d["vh"] - 60 - 12 * d["rem"])
        check(d["open"] and d["h"] <= room + 1,
              f"{tag}: the pinned readout is {d['h']:.0f}px high, within the {room:.0f}px a screen {d['vh']}px high leaves it")
        if s["big"]:
            print(f"note: {tag}: the mark is bigger than the free band; it shows from where it starts")
        else:
            check(s["flaws"] == [], f"{tag}: the tapped mark lies whole in the free band, under neither the readout nor the step bar" + (f": {s['name']}: {s['flaws']}" if s["flaws"] else ""))
        if d["full"] > d["shown"] + 1:
            check(d["flow"] in ("auto", "scroll") and d["end"] is True,
                  f"{tag}: the readout shows {d['shown']}px of {d['full']}px and scrolls to its last line")
            kb["cut"] += 1
            # left at its end, then a step: the next readout starts at its first line
            ways = [w for w in ("1", "-1") if pg.locator(f"[id='{rid}'] .fk-steps:not([hidden]) .fk-step[data-fk-step='{w}']:not([aria-disabled='true'])").count()]
            if ways:
                ask(pg, rid, "const t = own('.fk-tip')[0]; t.scrollTop = t.scrollHeight; return t.scrollTop;")
                if press(pg, rid, ways[0]):
                    settle(pg, 200)
                    top = ask(pg, rid, "return own('.fk-tip')[0].scrollTop;")
                    check(top == 0, f"{tag}: after a step the readout starts at its first line again ({top}px down)")
                    kb["tops"] += 1
        kb["short"] += 1
    elif d and s:
        check(d["full"] <= d["shown"] + 1, f"{tag}: a readout with a place of its own is not cut ({d['shown']}px of {d['full']}px)")
        kb["own"] += 1
    pg.keyboard.press("Escape")
    settle(pg, 60)


# ---------- an axis or a grid line leaves the pointer to the mark under it ----------
RULES = """(id) => { const root = document.getElementById(id);
  const own = (s) => Array.from(root.querySelectorAll(s)).filter((n) => n.closest('[data-fk]') === root && n.getClientRects().length);
  const marks = own('[data-tip]');
  const out = { lines: 0, taking: [], on: [], over: 0 };
  for (const l of own('.fk-plot .fk-axis, .fk-plot .fk-grid')) {
    out.lines++;
    const what = l.localName + '.' + (l.getAttribute('class') || '');
    if (getComputedStyle(l).pointerEvents !== 'none') out.taking.push(what);
    l.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' });
    const q = l.getBoundingClientRect();
    for (const t of [0.08, 0.3, 0.5, 0.7, 0.92]) {   // five points along the line (the diagonal of its thin box)
      const x = q.left + q.width * t, y = q.top + q.height * t;
      if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
      const e = document.elementFromPoint(x, y);
      if (e === l) out.on.push(what);
      else if (e && root.contains(e) && marks.some((m) => m.contains(e))) out.over++;
    }
  }
  return out; }"""


def rules(route, pg, r, w):
    """No axis and no grid line of a kit plot takes the pointer: a mark's hit area under one keeps the readout up."""
    d = pg.evaluate(RULES, r["id"])
    if not d["lines"]:
        return
    bad = d["taking"] + d["on"]
    check(not bad, f"{route} #{r['id']} at {w}: none of the {d['lines']} axis and grid lines takes the pointer; "
                   f"{d['over']} points on them answer for the mark underneath" + (f": {bad[:4]}" if bad else ""))
    kb["lines"] += d["lines"]
    kb["over"] += d["over"]



# A figure's caption (FigureFrame): the lines of the caption and of the source, in the caption's own type.
CAPTIONS = """() => Array.from(document.querySelectorAll('figure.fig > figcaption')).map((fc) => {
  const fig = fc.parentElement, cap = fc.querySelector(':scope > .fig-cap'), src = fc.querySelector(':scope > .fig-source');
  const table = fig.querySelector(':scope > details.fig-table');
  const em = parseFloat(getComputedStyle(fc).fontSize);
  const box = (n) => { if (!n) return null; const q = n.getBoundingClientRect(); return { l: q.left, t: q.top, r: q.right, b: q.bottom, w: q.width }; };
  // the lines of a text: the boxes of its runs, joined where they share a line and touch
  const lines = (n) => { const out = []; if (!n) return out;
    const walk = document.createTreeWalker(n, NodeFilter.SHOW_TEXT), range = document.createRange();
    for (let t = walk.nextNode(); t; t = walk.nextNode()) { range.selectNodeContents(t);
      for (const q of range.getClientRects()) { if (q.width < 1) continue;
        const on = out.find((o) => Math.abs(o.t - q.top) < 4 && q.left < o.r + em && q.right > o.l - em);
        if (on) { on.l = Math.min(on.l, q.left); on.r = Math.max(on.r, q.right); } else out.push({ t: q.top, l: q.left, r: q.right }); } }
    return out; };
  // 68ch of the caption's own type: the site's text measure
  let measure = 0;
  if (cap) { const probe = document.createElement('span'); probe.style.cssText = 'position:absolute;visibility:hidden;width:68ch;height:0';
    cap.appendChild(probe); measure = probe.getBoundingClientRect().width; probe.remove(); }
  const cl = lines(cap), sl = lines(src), lefts = [];
  cl.forEach((x) => { if (!lefts.some((v) => Math.abs(v - x.l) < 3)) lefts.push(x.l); });
  return { id: fig.id, em, measure, fc: box(fc), cap: box(cap), src: box(src), lines: cl.length, cols: lefts.length,
    capMax: Math.max(0, ...cl.map((x) => x.r - x.l)), srcMax: Math.max(0, ...sl.map((x) => x.r - x.l)), reach: Math.max(0, ...cl.map((x) => x.r)),
    gap: cap ? parseFloat(getComputedStyle(cap).columnGap) || 0 : 0,
    order: !!cap && fc.firstElementChild === cap && (!src || cap.nextElementSibling === src) && (!table || !!(fc.compareDocumentPosition(table) & 4)) };
})"""


def captions(route, pg, w):
    """A caption is running text: it keeps a reading measure, and the foot of the figure still ends at the
    card's right edge (DESIGN rows 27 and 72). From 1000px a caption with a source shares the row with it, the
    caption on the wider track and held to 68ch; a caption alone runs in two even columns. Below 1000px, and in
    a side column too narrow for two, it is one column."""
    for f in pg.evaluate(CAPTIONS):
        if not f["cap"] or not f["lines"]:
            continue  # a source line only, or a figure in a closed record
        tag = f"{route} #{f['id']} at {w}"
        kb["caps"] += 1
        check(f["order"], f"{tag}: the caption comes first, then its source, then the data table")
        if w < 1000:
            check(f["cols"] == 1 and (not f["src"] or f["src"]["t"] >= f["cap"]["b"] - 0.5), f"{tag}: below 1000px the caption is one column, with the source under it")
            continue
        if f["src"]:
            check(f["cap"]["r"] <= f["src"]["l"] and abs(f["cap"]["t"] - f["src"]["t"]) <= 1 and f["cap"]["w"] + 0.5 >= f["src"]["w"],
                  f"{tag}: caption and source share the row and start on one line, the caption on the wider track ({f['cap']['w']:.0f}px, {f['src']['w']:.0f}px)")
            check(f["cols"] == 1 and max(f["capMax"], f["srcMax"]) <= f["measure"] + 1,
                  f"{tag}: no line of the caption or of the source is longer than 68ch ({f['capMax']:.0f}px and {f['srcMax']:.0f}px of {f['measure']:.0f}px)")
            check(abs(f["src"]["r"] - f["fc"]["r"]) <= 1, f"{tag}: the source ends at the right edge of the figure's foot")
            kb["pairs"] += 1
        elif f["fc"]["w"] + 0.5 >= 2 * 22 * f["em"] + f["gap"] and f["lines"] >= 2:
            half = (f["fc"]["w"] - f["gap"]) / 2
            check(f["cols"] == 2 and f["capMax"] <= half + 1 and f["reach"] > f["fc"]["l"] + f["fc"]["w"] / 2,
                  f"{tag}: a caption with no source runs in two even columns, so neither half of the foot is empty ({f['capMax']:.0f}px lines in {half:.0f}px columns)")
            check(f["capMax"] <= 1.15 * f["measure"], f"{tag}: and its lines stay within 15 per cent of 68ch ({f['capMax']:.0f}px of {f['measure']:.0f}px)")
            kb["solos"] += 1
        else:
            check(f["cols"] == 1 and f["capMax"] <= f["measure"] + 1, f"{tag}: a caption in a narrow column stays one column, under 68ch ({f['capMax']:.0f}px)")


with Browser() as b:
    kit_pages, bare = {}, []
    for route in PAGES:
        pg = b.page()
        asked = []
        # the script only: the dev server hands a stylesheet over as a module, and the kit's few rules
        # travel with FigureFrame's own styles wherever a figure is
        pg.on("request", lambda q: asked.append(q.url) if q.resource_type == "script" and "figkit" in q.url.lower()
              and not q.url.split("?")[0].endswith(".css") else None)
        pg.add_init_script(LISTEN)
        pg.goto(BASE + route)
        pg.wait_for_load_state("networkidle")
        found = roots(pg)
        loaded = pg.evaluate("document.documentElement.getAttribute('data-figkit')")
        if not found:
            # a page without a kit figure pays nothing for the kit
            if loaded or asked:
                check(False, f"{route}: has no [data-fk] figure but loads the figure kit ({asked or 'data-figkit set'})")
            bare.append(route)
            pg.context.close()
            continue
        kit_pages[route] = found
        check(loaded == "1", f"{route}: the kit script runs ({len(found)} kit figures)")
        for r in found:
            check(bool(r["id"]) and r["twins"] == 1, f"{route}: kit figure has an id of its own ('{r['id']}')")
            check(r["mode"] in ("read", "rove"), f"{route} #{r['id']}: data-fk is read or rove ('{r['mode']}')")
        drawn = {r["id"]: desktop(route, pg, r) for r in found}
        named = pg.evaluate("Array.from(document.querySelectorAll('.fig-table .tablewrap[role=\"region\"]')).map((w) => w.getAttribute('aria-label'))")
        check(len(set(named)) == len(named), f"{route}: the {len(named)} table regions each have a name of their own")
        for r in found:
            key_answer(route, pg, r)

        # the lettering, at every width the site is checked at
        for w in WIDTHS:
            pg.set_viewport_size({"width": w, "height": 900})
            settle(pg, 150)
            for r in found:
                flaws = lettering(pg, r["id"])
                check(flaws == [], f"{route} #{r['id']} at {w}: no lettering is cut off or printed over other lettering" + (f": {flaws[:6]}" if flaws else ""))
            over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            check(over <= 0, f"{route} at {w}: no sideways scroll ({over}px)")
        pg.context.close()

        # a finger
        c, t = open_page(b, route, **PHONE)
        for r in found:
            drawn[r["id"]] += phone(route, t, r)
            walk(route, t, r, calm=False, cap=4)  # QB-01 with the page's own smooth scrolling: a few steps each way
        c.close()

        # QB-01 in full, under reduced motion: every mark of every plot, Next to the end and Previous back,
        # the figures of a closed record included
        c, t = open_page(b, route, reduced_motion="reduce", **PHONE)
        shut = t.evaluate("""() => { const ds = Array.from(document.querySelectorAll('details:not([open])')).filter((d) => d.querySelector('.fk, [data-fk]'));
            ds.forEach((d) => { d.open = true; }); return ds.length; }""")
        if shut:
            settle(t, 400)
        for r in roots(t):
            walk(route, t, r, calm=True)
        c.close()
        for r in found:
            if not drawn[r["id"]]:
                print(f"note: {route} #{r['id']}: declares no data-fk-geom shapes; nothing drawn was measured")

        # reduced motion: the highlight changes at once
        c, m = open_page(b, route, viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        for r in found:
            moving = ask(m, r["id"], """return own('[data-tip], [data-series], .fk-key, .fk-tip').filter((n) =>
                getComputedStyle(n).transitionDuration.split(',').some((d) => parseFloat(d) > 0)).map(name);""")
            check(moving == [], f"{route} #{r['id']}: no transition on a mark under reduced motion" + (f": {moving[:6]}" if moving else ""))
        for r in found:
            placement(route, m, r)
        c.close()

        # no script: the figure is already whole
        c, n = open_page(b, route, viewport={"width": 1280, "height": 900}, java_script_enabled=False)
        wide = {r["id"]: ask(n, r["id"], "return own('[data-tip]').map(seen);") for r in found}
        for r in found:
            check(ask(n, r["id"], "return own('.fk-hint').every((h) => !seen(h)) && !own('.fk-tip').length;"),
                  f"{route} #{r['id']} without script: the hint stays hidden and there is no readout")
            check(any(wide[r["id"]]), f"{route} #{r['id']} without script: marks are drawn at 1280")
        n.set_viewport_size({"width": 390, "height": 844})
        settle(n, 150)
        for r in found:
            narrow = ask(n, r["id"], "return own('[data-tip]').map(seen);")
            gone = [i for i, (x, y) in enumerate(zip(wide[r["id"]], narrow)) if not (x or y)]
            check(any(narrow) and gone == [], f"{route} #{r['id']} without script: each of the {len(narrow)} marks has a box at 1280 or at 390" + (f": missing {gone[:8]}" if gone else ""))
        c.close()

        # the knowledge-base pass: the hint's room at first paint, and what Previous and Next answer
        hint_room(b, route, found)
        c, t = open_page(b, route, reduced_motion="reduce", **PHONE)
        for r in found:
            answer(route, t, r)
        c.close()
        c, m = open_page(b, route, viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        for r in found:
            hover(route, m, r)
        c.close()
        c, t = open_page(b, route, reduced_motion="reduce", **SHORT)
        if t.evaluate("""() => { const ds = Array.from(document.querySelectorAll('details:not([open])')).filter((d) => d.querySelector('.fk, [data-fk]'));
            ds.forEach((d) => { d.open = true; }); return ds.length; }"""):
            settle(t, 400)
        for r in roots(t):
            short(route, t, r)
        c.close()

        # axis and grid lines leave the pointer to the marks, in the wide drawing and in the narrow one
        c, m = open_page(b, route, viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        if m.evaluate("""() => { const ds = Array.from(document.querySelectorAll('details:not([open])')).filter((d) => d.querySelector('.fk, [data-fk]'));
            ds.forEach((d) => { d.open = true; }); return ds.length; }"""):
            settle(m, 400)
        for w in (1280, 390):
            m.set_viewport_size({"width": w, "height": 900})
            settle(m, 200)
            for r in roots(m):
                rules(route, m, r, w)
        c.close()

        # the caption's measure at every width, the figures of a closed record opened first
        c, m = open_page(b, route, viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        if m.locator("figure.fig > figcaption").count():
            m.evaluate("document.querySelectorAll('details:not([open])').forEach((d) => { if (d.querySelector('figure.fig')) d.open = true; })")
            for w in WIDTHS + [1920]:
                m.set_viewport_size({"width": w, "height": 900})
                settle(m, 200)
                captions(route, m, w)
        c.close()

    other_engine(b, "webkit", kit_pages)
    hint_in(b, "webkit", kit_pages)

    check(tally["moves"] > 0, f"a finger stepped {tally['steps']} times through {tally['plots']} plots, and the page followed the mark {tally['moves']} times")
    check(tally["rested"] > 0, f"the resting-pointer rule was tried on {tally['rested']} figures whose first tap moved the page")
    check(tally["choice"] > 0, f"the floating readout was placed for {tally['placed']} marks; {tally['choice']} had a plain place to compare with")
    check(tally["keys"] > 0, f"the keyboard read {tally['keys']} marks with the readout on screen")
    check(kb["hints"] > 0, f"the hint's room was measured on {kb['hints']} figure loads, before the kit's script and after it")
    check(kb["steps"] > 0 and kb["hovers"] > 0 and kb["keys"] > 0, f"{kb['steps']} step bars and {kb['keys']} legend keys were held down, and {kb['hovers']} step bars pointed at")
    check(kb["pairs"] > 0 and kb["solos"] > 0, f"the caption's measure was read {kb['caps']} times: {kb['pairs']} with the source beside it, {kb['solos']} in two columns")
    check(kb["short"] > 0 and kb["cut"] > 0 and kb["tops"] > 0, f"on a short screen {kb['short']} pinned readouts kept to their room; {kb['cut']} of them were cut and scrolled to their last line, {kb['tops']} started at the first line after a step; {kb['own']} with a place of their own were left whole")
    check(kb["lines"] > 0 and kb["over"] > 0, f"{kb['lines']} axis and grid lines were tried in the wide and the narrow drawings: none takes the pointer, and {kb['over']} points on them answer for the mark underneath")
    check("/cv/" in bare, "/cv/ has no kit figure and loads no figure-kit script")
    check(len(bare) + len(kit_pages) == len(PAGES), f"{len(bare)} pages without a kit figure load no figure-kit script; {len(kit_pages)} use the kit")
    check(len(kit_pages) >= 1, f"the kit is in use: {sum(len(v) for v in kit_pages.values())} figures on {', '.join(kit_pages)}")
    check(b.errors == [], f"no console errors: {b.errors}")
