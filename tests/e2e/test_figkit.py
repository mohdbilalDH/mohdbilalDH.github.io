# The figure kit (src/scripts/figkit.ts, src/styles/figkit.css, FigureFrame's kit="read|rove").
# Nothing here names a figure: the test finds every [data-fk] root on every route and holds each
# one to the same behaviour, then checks the numbers a figure declares (data-key + data-v) against
# the JSON file it names (data-fk-json) and the shapes it declares (data-fk-geom) against its scale.
# How a figure opts in is written down in 24dec/ledgers/figkit-contract.md.
import json
import pathlib
import re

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
    pg.keyboard.press("Home")
    first = state(pg, rid)
    check(not first["hidden"] and first["at"] == 0 and first["on"] in first["text"], f"{tag}: Home reads the first mark ({first['on']!r})")
    if first["of"] > 1:
        pg.keyboard.press("ArrowRight")
        nxt = state(pg, rid)
        check(nxt["at"] == 1 and nxt["on"] in nxt["text"] and (nxt["text"] != first["text"] or nxt["on"] == first["on"]),
              f"{tag}: ArrowRight moves the readout to the next mark ({nxt['on']!r})")
        pg.keyboard.press("End")
        last = state(pg, rid)
        check(last["at"] == last["of"] - 1 and last["on"] in last["text"], f"{tag}: End reads the last of {last['of']} marks ({last['on']!r})")
        check(last["zero"] == (1 if mode == "rove" else 0), f"{tag}: the tab order still holds {'one mark' if mode == 'rove' else 'no mark'}")
    else:
        print(f"note: {tag}: one mark only, nothing for the arrow keys to step to")
    pg.keyboard.press("Escape")
    check(state(pg, rid)["hidden"], f"{tag}: Escape hides the keyboard readout")
    pg.evaluate("document.activeElement && document.activeElement.blur()")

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
        c, t = open_page(b, route, viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
        for r in found:
            drawn[r["id"]] += phone(route, t, r)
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

    check("/cv/" in bare, "/cv/ has no kit figure and loads no figure-kit script")
    check(len(bare) + len(kit_pages) == len(PAGES), f"{len(bare)} pages without a kit figure load no figure-kit script; {len(kit_pages)} use the kit")
    check(len(kit_pages) >= 1, f"the kit is in use: {sum(len(v) for v in kit_pages.values())} figures on {', '.join(kit_pages)}")
    check(b.errors == [], f"no console errors: {b.errors}")
