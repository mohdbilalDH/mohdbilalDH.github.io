# Layout shift ceiling (DESIGN row 107: "nothing moves after the first paint").
#
# A lab measure: headless Chromium against the local server, no throttling, a fresh context (cold cache)
# for every load. It is not field data and it cannot stand in for a slow connection (row 107 states the
# limit: on a slow link the fonts arrive after the first paint and some lines still move).
# For each cell the page is loaded three times; the score of a load is the sum of its layout-shift
# entries (those without recent input) from navigation until 1.5s after the load event; the cell's
# value is the median of the three. A cell fails above 0.1, the "good" limit for cumulative layout shift.
#
# Cells: the six that row 107 names (24dec/ledgers/fix-P.md lists them: five were over 0.1 before that fix,
# the sixth was at 0.0616), then the home page, the projects index and one figure page at 390 and 1440.
# Left out on purpose: /projects/hallyu-india-events/explore/. It measured 0.2142 at 390 and 0.1219 at 1440
# on the published tree 01f7e5c (the map script builds the instrument after the first paint), so it could
# not pass there. A change that reserves the map's space was in the working tree, not yet accepted, when
# this file was written (with it the page measured 0.0003 and 0, the same method). When that change is
# accepted, add ("/projects/hallyu-india-events/explore/", 390) and (.., 1440) to CELLS below.
import statistics
from _lib import Browser, BASE, check

LIMIT = 0.1
CELLS = [
    ("/projects/kcci-heritage/", 390), ("/cv/ko/", 1440), ("/janghan/reception/", 1440), ("/404.html", 390),
    ("/projects/hallyu-indian-press/", 1440), ("/janghan/essays/organ-of-four-guilds/", 1440),  # row 107
    ("/", 390), ("/", 1440), ("/projects/", 390), ("/projects/", 1440),
    ("/projects/buddhist-bridges/", 390), ("/projects/buddhist-bridges/", 1440),  # the figure page
]
# Records every shift with what moved, so a failure can say which element to look at.
INIT = """
window.__shifts = [];
new PerformanceObserver(list => {
  for (const e of list.getEntries()) {
    if (e.hadRecentInput) continue;
    const src = (e.sources || []).slice(0, 2).map(s => {
      const n = s.node && s.node.nodeType === 1 ? s.node : s.node && s.node.parentElement;
      const cls = n && typeof n.className === 'string' && n.className.trim() ? '.' + n.className.trim().split(/\\s+/)[0] : '';
      return (n ? '<' + n.tagName.toLowerCase() + (n.id ? '#' + n.id : '') + cls + '>' : '(node gone)')
        + ' y ' + Math.round(s.previousRect.y) + ' to ' + Math.round(s.currentRect.y);
    });
    window.__shifts.push({v: e.value, t: Math.round(e.startTime), src});
  }
}).observe({type: 'layout-shift', buffered: true});
"""

with Browser() as b:
    for route, w in CELLS:
        runs = []
        for _ in range(3):
            ctx = b.browser.new_context(viewport={"width": w, "height": 844 if w == 390 else 900})
            pg = ctx.new_page()
            pg.add_init_script(INIT)
            pg.goto(BASE + route, wait_until="load")
            pg.wait_for_timeout(1500)
            runs.append(pg.evaluate("window.__shifts"))
            ctx.close()
        scores = [round(sum(s["v"] for s in r), 4) for r in runs]
        med = statistics.median(scores)
        why = ""
        if med > LIMIT:
            worst = sorted(max(runs, key=lambda r: sum(s["v"] for s in r)), key=lambda s: -s["v"])[:3]
            why = ("; largest shifts of the worst load: "
                   + "; ".join(f"{s['v']:.4f} at {s['t']}ms ({', '.join(s['src']) or 'no source'})" for s in worst)
                   + ". Something changed size after the first paint: reserve its space in CSS before the script or the "
                     "font arrives (DESIGN row 107; 24dec/ledgers/fix-P.md lists the causes found so far)")
        check(med <= LIMIT, f"{route} @ {w}px layout shift {med} (three loads: {scores}) is at most {LIMIT}{why}")
