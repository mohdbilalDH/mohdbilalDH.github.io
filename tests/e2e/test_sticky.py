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
#             Tab key does, no focused control lies wholly under a stuck element (WCAG 2.2 SC 2.4.11), and
#             none that fits in the screen below the bar lies partly under one. What keeps it so is measured
#             too: every control outside the bar has a scroll-margin-top of at least the bar's height and
#             the 4px focus ring, and on a project page --pnav-h is the height the section nav measures
#   headings  from 1000px each sticky heading column, while stuck, starts below the bar, ends inside the
#             viewport, has nothing painted over it and does not lie over a sibling; at 390 none is sticky
#   touch     under a finger (a touch context, where (pointer: coarse) matches) every link of the project
#             section nav takes a press area of at least 44px by 44px, its word and rule drawn where they are
#             with a mouse; no two areas meet, the list and the page grow no wider, and a tap beside a short
#             word still follows its link
#
# KNOWN holds what these checks find on the tree and nobody has yet decided to repair
# (kb-pass/ledgers/fix-V.md gives the numbers and crops). A known finding prints "known:" and does not
# fail; the same finding anywhere it is not listed fails. When a known finding is no longer measured the
# script says so: delete its entry then, and the check is a gate from that day.
# One entry was deleted that way on 25 Dec 2026: on the published tree 01f7e5c the events map painted over
# the section nav (owner item 67); the map now has a stacking context of its own, so "bar" is a gate on
# every route.
# A second was deleted on 26 Dec 2026: a control reached with Shift+Tab could stop under the bar (fix-V.md).
# Every control of a page with a bar now has a scroll-margin-top of the bar's height and the focus ring
# (ProjectNav.astro, janghan.css; kb-pass/ledgers/fix-W2A.md), so "focus back" is a gate on every route.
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
}
seen = set()
RING = 4  # how far a focus ring reaches outside its control: outline 2px, offset 2px (base.css, janghan.css)
HINT = ("A control of a page with a stuck bar takes a scroll-margin-top of the bar's height and the focus ring "
        "(ProjectNav.astro for .pnav, janghan.css for .jh-bar), so that focus scrolls it out from under the bar")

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

  walk(order, sel) {
    const els = [...document.querySelectorAll('main a[href], main button:not([disabled]), main input:not([disabled]), main select, main textarea, main summary, main [tabindex]:not([tabindex="-1"])')]
      .filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
    if (order === 'back') els.reverse();
    scrollTo(0, order === 'back' ? document.documentElement.scrollHeight : 0);
    const barEl = document.querySelector(sel);
    const out = {n: 0, hidden: [], partly: [], tall: 0, margin: null, marginOf: '', barH: barEl.getBoundingClientRect().height};
    for (const el of els) {
      el.focus(); if (document.activeElement !== el) continue;
      out.n++;
      const c = this.cover(el), at = () => this.name(el) + ' (' + c.h + 'px high, top at ' + c.top + 'px) under ' + c.by + ' at scroll ' + Math.round(scrollY);
      if (c.state === 'hidden') out.hidden.push(at());
      else if (c.state === 'partly') {
        // a control taller than the screen below the bar cannot be shown whole wherever the page stops
        const b = this.bar(sel);
        if (el.getBoundingClientRect().height <= innerHeight - (b && b.stuck ? b.bottom : 0)) out.partly.push(at()); else out.tall++;
      }
      // the bar's own links stay in the bar: they need no margin, and with one the page would move under them
      if (!barEl.contains(el)) { const m = parseFloat(getComputedStyle(el).scrollMarginTop) || 0;
        if (out.margin === null || m < out.margin) { out.margin = m; out.marginOf = this.name(el); } }
    }
    if (document.activeElement) document.activeElement.blur();
    scrollTo(0, 0);
    return out; },
  // --pnav-h as the browser resolves it, in px
  pnavH() { const d = document.createElement('div'); d.style.cssText = 'position:absolute;visibility:hidden;height:var(--pnav-h, 0px)';
    document.body.append(d); const h = d.getBoundingClientRect().height; d.remove(); return h; },

  // The section nav's links. Drawn: the link's own box and the rule under its word, with the list and the
  // page at their start. Press: that box joined with the box of its ::after, where it has one. Reach: with
  // the link in the middle of the list, a press 21px from its centre, to either side, above and below,
  // meets the link (asked of the page), once with the bar at rest in the screen and once with it stuck.
  navlinks() {
    const ul = document.querySelector('.pnav ul'), bar = ul.closest('.pnav'), px = v => parseFloat(v) || 0;
    scrollTo(0, 0); ul.scrollLeft = 0;
    const links = [...ul.querySelectorAll('a')], top = bar.getBoundingClientRect().top;
    const out = {wide: ul.scrollWidth, over: document.documentElement.scrollWidth - innerWidth, links: links.map(a => {
      const r = a.getBoundingClientRect(), s = getComputedStyle(a), c = getComputedStyle(a, '::after');
      let [t, b, l, rt] = [r.top, r.bottom, r.left, r.right];
      if (c.content !== 'none' && c.position === 'absolute') {
        t = Math.min(t, r.top + px(s.borderTopWidth) + px(c.top)); b = Math.max(b, r.bottom - px(s.borderBottomWidth) - px(c.bottom));
        l = Math.min(l, r.left + px(s.borderLeftWidth) + px(c.left)); rt = Math.max(rt, r.right - px(s.borderRightWidth) - px(c.right));
      }
      return {text: a.textContent.trim(), href: a.getAttribute('href'), box: [r.left, r.top, r.width, r.height].map(v => +v.toFixed(2)),
              rule: s.borderBottomWidth + ' ' + s.borderBottomStyle, pw: +(rt - l).toFixed(2), ph: +(b - t).toFixed(2), l, r: rt, reach: true}; })};
    for (const y of [top - 100, top + 600]) {
      scrollTo(0, Math.max(0, y));
      links.forEach((a, i) => { this.mid(ul, a);
        const r = a.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        const on = (x, y) => { const h = document.elementFromPoint(x, y); return h === a || (!!h && a.contains(h)); };
        if (!(on(cx - 21, cy) && on(cx + 21, cy) && on(cx, cy - 21) && on(cx, cy + 21))) out.links[i].reach = false; });
    }
    ul.scrollLeft = 0; scrollTo(0, 0);
    return out; },
  mid(ul, a) { ul.scrollLeft = 0; const r = a.getBoundingClientRect(), u = ul.getBoundingClientRect();
    ul.scrollLeft = Math.max(0, r.left + r.width / 2 - u.left - ul.clientWidth / 2); },
  // The bar at rest in the screen. The nav's own script moves the list when the section in view changes,
  // so the page is put in place first and the point to tap is read only after that script has run.
  rest() { const bar = document.querySelector('.pnav'); scrollTo(0, 0); scrollTo(0, Math.max(0, bar.getBoundingClientRect().top - 100)); },
  // a point 2px outside the drawn left edge of the link with the shortest word
  beside() { const ul = document.querySelector('.pnav ul');
    const a = [...ul.querySelectorAll('a')].sort((p, q) => p.getBoundingClientRect().width - q.getBoundingClientRect().width)[0];
    this.mid(ul, a); const r = a.getBoundingClientRect();
    return {text: a.textContent.trim(), href: a.getAttribute('href'), w: +r.width.toFixed(2), x: r.left - 2, y: r.top + r.height / 2}; },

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
                    f = pg.evaluate("([o, s]) => window.__st.walk(o, s)", [order, BAR])
                    finding(f"focus {order}", route, not f["hidden"],
                            f"{at} walking {word} through {f['n']} controls, none stops wholly under a stuck element" if not f["hidden"] else
                            f"{at} walking {word}, {len(f['hidden'])} of {f['n']} focused controls lie wholly under a stuck element: {'; '.join(f['hidden'][:3])}. "
                            + HINT)
                    tall = f" ({f['tall']} taller than the screen below the bar, which no scroll position shows whole)" if f["tall"] else ""
                    finding(f"focus {order} partly", route, not f["partly"],
                            f"{at} walking {word}, no control that fits below the bar stops partly under a stuck element{tall}" if not f["partly"] else
                            f"{at} walking {word}, {len(f['partly'])} of {f['n']} focused controls that fit below the bar lie partly under a stuck element: "
                            f"{'; '.join(f['partly'][:3])}. " + HINT)
                # the margin that does it, measured against the bar as it is drawn (f is the backward walk)
                check(f["margin"] is not None and f["margin"] >= f["barH"] + RING - 0.05,
                      f"{at} every control outside the bar has a scroll-margin-top of at least the bar's {round(f['barH'], 2)}px and the {RING}px focus ring: "
                      f"the least is {f['margin']}px on {f['marginOf']}")
                if route in PNAV:
                    v = pg.evaluate("() => window.__st.pnavH()")
                    check(abs(v - f["barH"]) < 0.1, f"{at} --pnav-h ({round(v, 2)}px) is the height the section nav measures ({round(f['barH'], 2)}px)")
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

    # ——— the section nav under a finger ———
    for w, h in VIEWS:
        ctxs = [b.browser.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce"),
                b.browser.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce", has_touch=True, is_mobile=True)]
        for c in ctxs:
            c.add_init_script(LIB)
        mouse, touch = (c.new_page() for c in ctxs)
        for route in PNAV:
            for pg in (mouse, touch):
                pg.goto(BASE + route, wait_until="networkidle", timeout=60000)
                pg.evaluate("document.fonts.ready.then(() => true)")
            at = f"{route} @ {w}px, touch"
            check(touch.evaluate("matchMedia('(pointer: coarse)').matches") and not mouse.evaluate("matchMedia('(pointer: coarse)').matches"),
                  f"{at}: the page sees a coarse pointer")
            m, t = (pg.evaluate("() => window.__st.navlinks()") for pg in (mouse, touch))
            drawn = lambda n: [(x["text"], x["box"], x["rule"]) for x in n["links"]]
            moved = [(a[0], a[1], c[1]) for a, c in zip(drawn(m), drawn(t)) if a != c]
            check(len(t["links"]) > 0 and len(m["links"]) == len(t["links"]) and not moved and m["wide"] == t["wide"],
                  f"{at}: the {len(t['links'])} section-nav links, each with its rule, are drawn where they are with a mouse, and the list is as wide "
                  f"({t['wide']}px; with a mouse {m['wide']}px): {moved}")
            small = [(x["text"], x["pw"], x["ph"]) for x in t["links"] if x["pw"] < 44 - 0.01 or x["ph"] < 44 - 0.01]
            least = min(t["links"], key=lambda x: x["box"][2])
            check(not small, f"{at}: each section-nav link takes a press area of at least 44px by 44px (the shortest word, \"{least['text']}\", is drawn "
                             f"{least['box'][2]}px wide and takes {least['pw']}px by {least['ph']}px): {small}")
            lost = [x["text"] for x in t["links"] if not x["reach"]]
            check(not lost, f"{at}: a press 21px from the centre of each link, to either side, above and below, meets the link, at rest and stuck: {lost}")
            gaps = [(round(nx["l"] - x["r"], 2), x["text"], nx["text"]) for x, nx in zip(t["links"], t["links"][1:])]
            check(all(g[0] > 0.01 for g in gaps), f"{at}: no two press areas meet (the closest two are {min(gaps)[0]}px apart): {[g for g in gaps if g[0] <= 0.01]}")
            check(t["over"] <= 0, f"{at}: no sideways scroll ({t['over']}px)")
            # The two checks above are the gate: they fail on a tree without the press area. The tap below does not
            # tell the two apart (under a touch context Chromium itself moves a near miss to the nearest link, so
            # it also passed before the area was there); it shows that a real tap beside the word still follows
            # the link, that is, that the area swallows nothing.
            if least["box"][2] < 44:
                touch.evaluate("() => window.__st.rest()")
                touch.wait_for_timeout(300)
                pt = touch.evaluate("() => window.__st.beside()")
                touch.touchscreen.tap(pt["x"], pt["y"])
                touch.wait_for_timeout(150)
                check(touch.evaluate("location.hash") == pt["href"], f"{at}: a tap 2px to the left of \"{pt['text']}\" ({pt['w']}px wide) follows its link to {pt['href']}: "
                                                                    f"{touch.evaluate('location.hash')!r}")
        for c in ctxs:
            c.close()

for key in KNOWN:
    if key not in seen:
        print(f"note: the known finding {key} was not measured on this tree; delete its KNOWN entry in tests/e2e/test_sticky.py so the check becomes a gate")
print("ok: sticky states hold at 390 and 1440")
