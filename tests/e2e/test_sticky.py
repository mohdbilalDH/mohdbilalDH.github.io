# Sticky states: what happens under and beside the things that stay put while the page scrolls.
#
# Stuck elements on this site: the project section nav (.pnav, ProjectNav.astro, the only sticky bar of
# the main site), the edition's bar (.jh-bar), and from 1000px the heading columns that stay beside a long
# list or a long text (DESIGN rows 91, 93, 101) with the stepped figure of the KCCI page. Nothing here
# takes a screenshot: every check reads boxes and asks the browser what is painted at a point.
# At 390x844 and 1440x900, with reduced motion so that a jump is a jump:
#   anchors   every in-page link (the bar's own first) lands its target, and the target's heading, below
#             the stuck bar and inside the viewport
#   bar       at every 60px of scroll the stuck bar is the top thing in its own box (27 points of the box;
#             60px so that anything 44px high that passes under the bar is met at least once)
#   focus     walking the controls of <main> forward and backward with focus(), which scrolls the way the
#             Tab key does, no focused control lies wholly under a stuck element (WCAG 2.2 SC 2.4.11)
#   headings  from 1000px each sticky heading column, while stuck, starts below the bar, ends inside the
#             viewport, has nothing painted over it and does not lie over a sibling; at 390 none is sticky
#
# KNOWN holds what these checks find on the tree and nobody has yet decided to repair
# (kb-pass/ledgers/fix-V.md gives the numbers and crops). A known finding prints "known:" and does not
# fail; the same finding anywhere it is not listed fails. When a known finding is no longer measured the
# script says so: delete its entry then, and the check is a gate from that day.
# One entry was deleted that way on 25 Dec 2026: on the published tree 01f7e5c the events map painted over
# the section nav (owner item 67); the map now has a stacking context of its own, so "bar" is a gate on
# every route.
from _lib import Browser, BASE, check

VIEWS = [(390, 844), (1440, 900)]
BAR = ".pnav, .jh-bar"
PNAV = ["/projects/buddhist-bridges/", "/projects/hallyu-india-events/", "/projects/hallyu-indian-press/", "/projects/kcci-heritage/"]
JHBAR = ["/janghan/", "/janghan/method/", "/janghan/places/", "/janghan/reception/", "/janghan/essays/who-made-it/", "/janghan/read/jh01-004/"]
NO_BAR = ["/cv/", "/cv/ko/", "/publications/", "/about/"]
LONG = ["/janghan/read/issue-1/", "/janghan/read/doubt/"]  # tens of thousands of px: heading columns only
# the decisions pinned: these are sticky from 1000px (rows 91, 101; row 93; the KCCI stepped figure)
STICKY = {
    "/cv/": ".rec-head", "/cv/ko/": ".rec-head", "/publications/": ".rec-head", "/about/": ".about-side, .work-head",
    "/janghan/": ".jh-split > :first-child", "/janghan/method/": ".jh-split > :first-child",
    "/janghan/places/": ".jh-split > :first-child", "/janghan/reception/": ".jh-split > :first-child",
    "/janghan/essays/who-made-it/": ".essay__s h2", "/janghan/read/jh01-004/": ".item-side",
    "/janghan/read/issue-1/": ".whole__h", "/janghan/read/doubt/": ".dr__h", "/projects/kcci-heritage/": ".scrolly-fig",
}
KNOWN = {
    # key: (kind, route or None for every route) -> where it is written up
    # every route with a bar, not a list of routes: which control stops under the bar moves with the page's
    # height, so a list would fail on the next change of copy while the cause (below) stayed the same
    ("focus back", None): "no scroll-padding-top: a control reached with Shift+Tab can stop under the bar (fix-V.md, for the owner)",
}
seen = set()

LIB = r"""
window.__st = {
  name(el) { if (!el) return '(nothing)';
    const cls = typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/)[0] : '';
    const txt = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 32);
    return '<' + el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + cls + '>' + (txt ? ' "' + txt + '"' : ''); },
  bar(sel) { const el = document.querySelector(sel); if (!el) return null;
    const r = el.getBoundingClientRect();
    return {el, top: r.top, bottom: r.bottom, stuck: getComputedStyle(el).position === 'sticky' && r.top <= 0.5 && r.bottom > 0}; },
  frame() { return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); },
  // the stuck element painted over el at a point, if there is one
  stuckOver(el, x, y) {
    const top = document.elementFromPoint(x, y);
    if (!top || el.contains(top) || top.contains(el)) return null;
    for (let n = top; n && n !== document.documentElement; n = n.parentElement) {
      const p = getComputedStyle(n).position;
      if ((p === 'sticky' || p === 'fixed') && !n.contains(el)) return n;
    }
    return null; },
  // 'hidden' when every sampled point of el that is inside the viewport lies under a stuck element; the
  // points include its first and last pixel rows, so a control that shows 3px below the bar is 'partly'
  cover(el) {
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return {state: 'none'};
    const pts = [[.5,.5],[.1,.15],[.9,.15],[.1,.85],[.9,.85]].map(([fx, fy]) => [r.left + r.width * fx, r.top + r.height * fy])
      .concat([.1, .5, .9].flatMap(fx => [[r.left + r.width * fx, r.top + 1], [r.left + r.width * fx, r.bottom - 1]]))
      .filter(([x, y]) => x >= 0 && y >= 0 && x < innerWidth && y < innerHeight);
    if (!pts.length) return {state: 'offscreen'};
    const over = pts.map(([x, y]) => this.stuckOver(el, x, y)), n = over.filter(Boolean).length;
    return {state: n === pts.length ? 'hidden' : n ? 'partly' : 'clear', by: this.name(over.find(Boolean)), top: Math.round(r.top), h: Math.round(r.height)}; },

  async anchors(sel, max) {
    const out = {n: 0, bad: [], more: 0, least: null}, done = new Set();
    for (const a of document.querySelectorAll('a[href^="#"]')) {
      const id = decodeURIComponent(a.getAttribute('href').slice(1));
      if (!id || id === 'main' || done.has(id) || !a.getClientRects().length) continue;
      done.add(id);
      if (out.n >= max) { out.more++; continue; }
      const t = document.getElementById(id);
      if (!t) { out.bad.push('#' + id + ': no element has this id'); continue; }
      // an <a> inside an svg has no click(): send it the event a click sends
      if (a.click) a.click(); else a.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window}));
      await this.frame();
      if (!t.getClientRects().length) continue;  // a target that is not rendered: not a sticky matter
      out.n++;
      const b = this.bar(sel), limit = b && b.stuck ? b.bottom : 0, tr = t.getBoundingClientRect();
      // its heading: the one that labels it, else the first one inside it that is rendered (a heading in a
      // closed panel, such as the map's "Filters", has no box and is not what the reader lands on)
      const lab = t.getAttribute('aria-labelledby'), shown = e => e && e.getClientRects().length ? e : null;
      const hd = t.matches('h1,h2,h3,h4,h5,h6') ? t : shown(lab && document.getElementById(lab)) || [...t.querySelectorAll('h1,h2,h3,h4,h5,h6')].find(shown) || t;
      const hr = hd.getBoundingClientRect(), c = this.cover(hd);
      const gap = Math.round(Math.min(tr.top, hr.top) - limit);
      if (out.least === null || gap < out.least) out.least = gap;
      if (tr.top < limit - 0.5) out.bad.push('#' + id + ': the target lands at ' + Math.round(tr.top) + 'px, above the bar\'s lower edge at ' + Math.round(limit) + 'px');
      else if (tr.top > innerHeight - 1) out.bad.push('#' + id + ': the target lands below the viewport, at ' + Math.round(tr.top) + 'px');
      else if (hr.top < limit - 0.5 || c.state === 'hidden' || c.state === 'partly')
        out.bad.push('#' + id + ': its heading ' + this.name(hd) + ' at ' + Math.round(hr.top) + 'px lies under ' + (c.by || 'the bar') + ' (lower edge ' + Math.round(limit) + 'px)');
    }
    scrollTo(0, 0);
    return out; },

  sweep(sel, step) {
    const bar = document.querySelector(sel), out = {stuck: 0, covered: 0, from: null, to: null, worst: 0, by: {}};
    const end = document.documentElement.scrollHeight - innerHeight;
    for (let y = step; y <= end; y += step) {
      scrollTo(0, y);
      const r = bar.getBoundingClientRect();
      if (r.top > 0.5 || r.bottom <= 0) continue;
      out.stuck++; let hit = 0, pts = 0;
      for (const fx of [.03, .15, .27, .39, .5, .61, .73, .85, .97]) for (const fy of [.2, .5, .8]) {
        pts++;
        const el = document.elementFromPoint(r.left + r.width * fx, r.top + r.height * fy);
        if (!el || bar.contains(el)) continue;
        hit++; const k = this.name(el).slice(0, 60); out.by[k] = (out.by[k] || 0) + 1;
      }
      if (hit) { out.covered++; if (out.from === null) out.from = y; out.to = y; out.worst = Math.max(out.worst, Math.round(100 * hit / pts)); }
    }
    scrollTo(0, 0);
    out.by = Object.entries(out.by).sort((a, b) => b[1] - a[1]).slice(0, 3).map(e => e[0]);
    out.h = Math.round(bar.getBoundingClientRect().height);
    return out; },

  walk(order) {
    const els = [...document.querySelectorAll('main a[href], main button:not([disabled]), main input:not([disabled]), main select, main textarea, main summary, main [tabindex]:not([tabindex="-1"])')]
      .filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
    if (order === 'back') els.reverse();
    scrollTo(0, order === 'back' ? document.documentElement.scrollHeight : 0);
    const out = {n: 0, hidden: []};
    for (const el of els) {
      el.focus(); if (document.activeElement !== el) continue;
      out.n++;
      const c = this.cover(el);
      if (c.state === 'hidden') out.hidden.push(this.name(el) + ' (' + c.h + 'px high, top at ' + c.top + 'px) under ' + c.by + ' at scroll ' + Math.round(scrollY));
    }
    if (document.activeElement) document.activeElement.blur();
    scrollTo(0, 0);
    return out; },

  // every element of <main> that sticks to the top, other than the bar
  sticky(sel) { const bar = document.querySelector(sel);
    return [...document.querySelectorAll('main *')].filter(el => { if (el === bar) return false;
      const cs = getComputedStyle(el); return cs.position === 'sticky' && cs.top !== 'auto' && el.getClientRects().length > 0; }); },
  pinned(q) { return [...document.querySelectorAll(q)].filter(el => getComputedStyle(el).position === 'sticky').length; },
  heads(sel, max) {
    scrollTo(0, 0);
    const all = this.sticky(sel), pick = all.length <= max ? all : [...all.slice(0, max - 1), all[all.length - 1]];
    const out = {found: all.length, checked: 0, stuck: 0, bad: [], names: [...new Set(all.map(e => this.name(e).split(' ')[0]))].slice(0, 4)};
    const nat = pick.map(el => el.getBoundingClientRect().top);  // at scroll 0 nothing below the fold is stuck yet
    pick.forEach((el, i) => {
      out.checked++;
      const top = parseFloat(getComputedStyle(el).top), par = el.parentElement;
      const room = par.getBoundingClientRect().height - el.getBoundingClientRect().height;
      let wasStuck = false;
      for (const f of [0.15, 0.5, 0.85]) {
        scrollTo(0, Math.max(0, nat[i] - top + f * room));
        const r = el.getBoundingClientRect();
        if (Math.abs(r.top - top) > 1) continue;  // not stuck here: its track is shorter than its parent
        wasStuck = true;
        const b = this.bar(sel), at = this.name(el) + ' at scroll ' + Math.round(scrollY);
        if (b && b.stuck && r.top < b.bottom - 0.5) out.bad.push(at + ': starts at ' + Math.round(r.top) + 'px, under the bar that ends at ' + Math.round(b.bottom) + 'px');
        if (r.bottom > innerHeight + 0.5) out.bad.push(at + ': ends ' + Math.round(r.bottom - innerHeight) + 'px below the viewport, so its foot cannot be read while it is stuck');
        const txt = [el, ...el.querySelectorAll('*')].find(n => [...n.childNodes].some(c => c.nodeType === 3 && c.textContent.trim())) || el;
        const tr = txt.getBoundingClientRect(), over = document.elementFromPoint(tr.left + Math.min(tr.width / 2, 40), tr.top + tr.height / 2);
        if (over && !el.contains(over) && !over.contains(el)) out.bad.push(at + ': ' + this.name(over) + ' is painted over it');
        for (const s of par.children) {
          if (s === el || !s.getClientRects().length) continue;
          const q = s.getBoundingClientRect();
          if (q.left < r.right - 1 && q.right > r.left + 1 && q.top < r.bottom - 1 && q.bottom > r.top + 1) { out.bad.push(at + ': lies over its sibling ' + this.name(s)); break; }
        }
      }
      if (wasStuck) out.stuck++;
    });
    scrollTo(0, 0);
    return out; },
};
"""


def finding(kind, route, ok, msg):
    """A check that may be a known finding: see KNOWN at the top."""
    if ok:
        return check(True, msg)
    why = KNOWN.get((kind, route)) or KNOWN.get((kind, None))
    if not why:
        raise SystemExit(f"FAIL: {msg}")
    seen.add((kind, route) if (kind, route) in KNOWN else (kind, None))
    print(f"known: {msg} [{why}]")


with Browser() as b:
    for w, h in VIEWS:
        ctx = b.browser.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce")
        ctx.add_init_script(LIB)
        pg = ctx.new_page()
        for route in PNAV + JHBAR + NO_BAR + LONG:
            pg.goto(BASE + route, wait_until="networkidle", timeout=60000)
            pg.evaluate("document.fonts.ready.then(() => true)")
            at = f"{route} @ {w}px"
            has_bar = route in PNAV + JHBAR or route in LONG
            if has_bar:
                check(pg.evaluate("s => { const e = document.querySelector(s); return !!e && getComputedStyle(e).position === 'sticky'; }", BAR),
                      f"{at} has a sticky bar ({BAR})")
            if route in PNAV + JHBAR:
                a = pg.evaluate("([s, n]) => window.__st.anchors(s, n)", [BAR, 16])
                check(not a["bad"], (f"{at} {a['n']} in-page links land their target and its heading clear of the bar, the closest by {a['least']}px"
                                     if a["n"] else f"{at} has no in-page link to follow")
                                    + (f" ({a['more']} more links not followed)" if a["more"] else "") + (": " + "; ".join(a["bad"][:6]) if a["bad"] else ""))
                s = pg.evaluate("([s, n]) => window.__st.sweep(s, n)", [BAR, 60])
                check(s["stuck"] > 0, f"{at} the bar ({s['h']}px high) stays stuck while the page scrolls ({s['stuck']} positions)")
                finding("bar", route, not s["covered"],
                        f"{at} nothing paints over the stuck bar" if not s["covered"] else
                        f"{at} the stuck bar is painted over at {s['covered']} of {s['stuck']} positions (scroll {s['from']} to {s['to']}px), up to {s['worst']}% of "
                        f"its box, by {'; '.join(s['by'])}. A stuck bar must stay on top: contain the stacking of what covers it (isolation: isolate)")
                for order, word in (("fwd", "forward"), ("back", "backward")):
                    f = pg.evaluate("o => window.__st.walk(o)", order)
                    finding(f"focus {order}", route, not f["hidden"],
                            f"{at} walking {word} through {f['n']} controls, none stops wholly under a stuck element" if not f["hidden"] else
                            f"{at} walking {word}, {len(f['hidden'])} of {f['n']} focused controls lie wholly under a stuck element: {'; '.join(f['hidden'][:3])}. "
                            "The page needs scroll-padding-top of the bar's height, so that a focused control is scrolled out from under it")
            hd = pg.evaluate("([s, n]) => window.__st.heads(s, n)", [BAR if has_bar else "#no-bar", 8])
            if w < 1000:
                check(hd["found"] == 0, f"{at} no heading column is sticky on a phone: {hd['names']}")
                continue
            if route in STICKY:
                n = pg.evaluate("q => window.__st.pinned(q)", STICKY[route])
                check(n > 0, f"{at} {STICKY[route]} is sticky ({n}; DESIGN rows 91, 93, 101)")
            if hd["found"]:
                check(not hd["bad"], f"{at} {hd['stuck']} of {hd['checked']} sticky heading columns checked stick ({hd['found']} on the page: {', '.join(hd['names'])}); "
                                     "each starts below the bar, ends inside the viewport, is not painted over and lies over no sibling"
                                     + (": " + "; ".join(hd["bad"][:6]) if hd["bad"] else ""))
        ctx.close()

for key in KNOWN:
    if key not in seen:
        print(f"note: the known finding {key} was not measured on this tree; delete its KNOWN entry in tests/e2e/test_sticky.py so the check becomes a gate")
print("ok: sticky states hold at 390 and 1440")
