# Layout ceilings: the spacing result of the redesign (DESIGN rows 90 to 107) as a gate.
#
# What is measured, with no screenshot, on the 40 routes of tests/layout_routes.txt at seven widths
# (320, 390, 768, 1024, 1440, 1500, 1920), the way 24dec/tools/capture.py measured the redesign:
#   overflow  the page is wider than the viewport (scrollWidth - clientWidth, px)
#   band      a vertical stretch inside <main> over 96px with no text, image, svg or control in it
#   narrow    from 1000px wide: a run of 240px or more where content stops before 62% of the content
#             box (a left-aligned block with nothing beside it; DESIGN "one right edge")
# Each route and width is one cell. tests/layout_ceilings.json holds, for every cell that has any, the
# bands and narrow runs of the tree it was generated from. A cell fails when it is worse than that:
#   overflow  any at all. Overflow is never written into the ceilings.
#   band      the nth tallest band is more than 4px taller than the nth tallest in the ceiling; a band
#             the ceiling does not have counts against 96px, so it fails from 101px.
#   narrow    the nth longest run is more than 40px longer than the nth longest in the ceiling; a run
#             the ceiling does not have fails from 280px.
# Why those tolerances. A band is rounded to a whole pixel and moves by a pixel or two when a browser
# build rounds a font metric differently; the smallest step of the spacing scale is 8px (--s-1), so 4px
# lets rendering noise through and still stops a change of one step. A narrow run is read in slices of
# 40px, so a 1px move can lengthen it by one slice: one slice is allowed, two are not.
# A cell that is better than its ceiling passes; the script says how many, so the ceiling can be lowered.
#
# When a design decision changes these numbers on purpose (a new DESIGN.md row), regenerate the file:
#   LAYOUT_CEILINGS=write tests/run.sh test_layout_ceilings.py
# and commit tests/layout_ceilings.json with the change. Never regenerate to silence a failure that no
# decision explains: read the cell it names first.
import asyncio, datetime, json, os, subprocess
from pathlib import Path
from playwright.async_api import async_playwright
from _lib import BASE, check

TESTS = Path(__file__).resolve().parent.parent
ROUTES = [l.strip() for l in (TESTS / "layout_routes.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
CEILINGS = TESTS / "layout_ceilings.json"
WIDTHS = [320, 390, 768, 1024, 1440, 1500, 1920]
BAND, BAND_TOL, RUN, RUN_STEP = 96, 4, 240, 40
WRITE = os.environ.get("LAYOUT_CEILINGS") == "write"
JOBS = int(os.environ.get("LAYOUT_JOBS", "6"))  # pages loading at once

# The measure is capture.py's, unchanged, plus a name for what stands above and below each band.
JS = r"""async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  for (let y = 0, h = document.documentElement.scrollHeight; y < h; y += 700) { scrollTo(0, y); await wait(60); }  // bring lazy images in
  scrollTo(0, 0); await wait(150); await document.fonts.ready;
  const de = document.documentElement, vw = de.clientWidth;
  const main = document.querySelector('main') || document.body;
  const media = new Set(['IMG','svg','SVG','CANVAS','VIDEO','INPUT','BUTTON','SELECT','TEXTAREA','HR','IFRAME']);
  const name = el => { if (!el) return 'the top of main';
    const cls = typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/)[0] : '';
    const txt = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 36);
    return '<' + el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + cls + '>' + (txt ? ' "' + txt + '"' : ''); };
  const rects = [];
  main.querySelectorAll('*').forEach(el => {
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return;
    const hasText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!hasText && !media.has(el.tagName)) return;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return;
    rects.push([r.top + scrollY, r.bottom + scrollY, r.left, r.right, el]);
  });
  rects.sort((a, b) => a[0] - b[0]);
  const mr = main.getBoundingClientRect();
  const gaps = []; let bottom = mr.top + scrollY, last = null;
  for (const r of rects) {
    if (r[0] - bottom > 96) gaps.push({from: Math.round(bottom), to: Math.round(r[0]), h: Math.round(r[0] - bottom), above: name(last), below: name(r[4])});
    if (r[1] > bottom) { bottom = r[1]; last = r[4]; }
  }
  const mb = mr.bottom + scrollY;
  if (mb - bottom > 96) gaps.push({from: Math.round(bottom), to: Math.round(mb), h: Math.round(mb - bottom), above: name(last), below: 'the foot of main'});
  const narrow = [];
  if (vw >= 1000 && rects.length) {
    const left = Math.min(...rects.map(r => r[2])), right = Math.max(...rects.map(r => r[3]));
    const box = right - left, step = 40; let run = null;
    const close = () => { if (run && run.to - run.from >= 240) narrow.push({...run, h: run.to - run.from, box: Math.round(box)}); run = null; };
    for (let y = mr.top + scrollY; y < mb; y += step) {
      const hit = rects.filter(r => r[0] < y + step && r[1] > y);
      const reach = hit.length ? Math.max(...hit.map(r => r[3])) - left : null;
      if (reach !== null && reach < 0.62 * box) {
        run = run || {from: Math.round(y), reach: 0, first: name(hit[0][4])};
        run.reach = Math.max(run.reach, Math.round(reach)); run.to = Math.round(y + step);
      } else close();
    }
    close();
  }
  return {over: de.scrollWidth - vw, gaps, narrow};
}"""


async def measure(done):
    """Fills and returns {(route, width): cell}; calls done(width, cells) as each width is finished."""
    cells = {}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for w in WIDTHS:
            # the context of capture.py: reduced motion on, so cards that fade in are in place
            ctx = await browser.new_context(viewport={"width": w, "height": 900 if w >= 768 else 800},
                                            reduced_motion="reduce", device_scale_factor=1)
            todo = list(ROUTES)

            async def worker():
                page = await ctx.new_page()
                while todo:
                    route = todo.pop(0)
                    for ms in (45000, 120000):  # a second, longer try when the machine was too busy to answer in time
                        try:
                            resp = await page.goto(BASE + route, wait_until="networkidle", timeout=ms)
                            if resp.status != 200:
                                cells[(route, w)] = {"error": f"HTTP {resp.status}: the route is gone; correct tests/layout_routes.txt"}
                                break
                            cells[(route, w)] = await page.evaluate(JS)
                            break
                        except Exception as e:
                            cells[(route, w)] = {"error": str(e)[:200]}
                await page.close()

            await asyncio.gather(*[worker() for _ in range(JOBS)])
            await ctx.close()
            done(w, cells)
        await browser.close()
    return cells


def totals(cells, widths):
    cs = [c for (r, w), c in cells.items() if w in widths and "error" not in c]
    return (f"{sum(1 for c in cs if c['gaps'])} cells with an empty band over {BAND}px, "
            f"{sum(g['h'] for c in cs for g in c['gaps'])} band px, {sum(1 for c in cs if c['narrow'])} cells with a narrow run "
            f"({sum(len(c['narrow']) for c in cs)} runs), "
            f"{sum(1 for c in cs if c['over'] > 0)} cells with overflow")


WHERE = ("Each line names the route, the width and the place. Repair the spacing with the rhythm tokens (DESIGN.md section 3, rows 90 "
         "to 107: blocks run to the page width, heading left and text right from 1000px, grid tracks minmax(0, 1fr)). Only if a new "
         "DESIGN.md row accepts the change: LAYOUT_CEILINGS=write tests/run.sh test_layout_ceilings.py")
ceil = json.loads(CEILINGS.read_text()) if CEILINGS.is_file() and not WRITE else None
if not WRITE:
    check(ceil is not None, f"{CEILINGS.name} exists (generate it: LAYOUT_CEILINGS=write tests/run.sh test_layout_ceilings.py)")
worse, better = [], []


def compare(w, cells):
    """One width against its ceilings, as soon as it is measured: prints the width's line, keeps what is worse."""
    lost = [f"{r}: {cells[(r, w)]['error']}" for r in ROUTES if "error" in cells[(r, w)]]
    check(not lost, f"{w}px: all {len(ROUTES)} routes load" + (f": {lost[:5]}" if lost else ""))
    found = []
    for r in ROUTES:
        c = cells[(r, w)]
        if c["over"] > 0:
            found.append(f"  {r} @{w}: the page is {c['over']}px wider than the viewport (a track without minmax(0, 1fr), or a fixed width)")
        if WRITE:
            continue
        cap = ceil["cells"].get(r, {}).get(str(w), {})
        got = sorted(c["gaps"], key=lambda g: -g["h"]); had = sorted((b["h"] for b in cap.get("bands", [])), reverse=True)
        for i, g in enumerate(got):
            lim = had[i] if i < len(had) else BAND
            if g["h"] > lim + BAND_TOL:
                found.append(f"  {r} @{w}: empty band of {g['h']}px at y {g['from']} to {g['to']}, between {g['above']} and {g['below']}; "
                             + (f"the ceiling for this band is {lim}px" if i < len(had) else f"the ceiling has no band here (limit {BAND}px)"))
        runs = sorted(c["narrow"], key=lambda n: -n["h"]); hadr = sorted((n["h"] for n in cap.get("narrow", [])), reverse=True)
        for i, n in enumerate(runs):
            lim = hadr[i] if i < len(hadr) else RUN - RUN_STEP
            if n["h"] > lim + RUN_STEP:
                found.append(f"  {r} @{w}: narrow left-aligned run of {n['h']}px at y {n['from']} to {n['to']}, content reaches {n['reach']}px of a "
                             f"{n['box']}px box, starting at {n['first']}; "
                             + (f"the ceiling for this run is {lim}px" if i < len(hadr) else "the ceiling has no run here"))
        if sum(g["h"] for g in got) < sum(had) - BAND_TOL or len(runs) < len(hadr):
            better.append(f"{r} @{w}")
    if WRITE:
        print(f"measured: {w}px, {totals(cells, {w})}", flush=True)
    elif not found:
        n = sum(1 for r in ROUTES if cells[(r, w)]["gaps"] or cells[(r, w)]["narrow"])
        print(f"ok: {w}px: {len(ROUTES)} routes, no overflow, no band or narrow run worse than its ceiling ({n} cells carry one)", flush=True)
    worse.extend(found)


cells = asyncio.run(measure(compare))
six = f"{len(ROUTES)} routes x 6 widths (without 1500, the set of the redesign record): {totals(cells, set(WIDTHS) - {1500})}"
print(f"measured: {six}")
print(f"measured: {len(ROUTES)} routes x {len(WIDTHS)} widths: {totals(cells, set(WIDTHS))}")

if WRITE:
    check(not worse, "no cell overflows, so the ceilings can be written (overflow is never a ceiling)" + (":\n" + "\n".join(worse) if worse else ""))
    git = lambda *a: subprocess.run(["git", *a], cwd=TESTS.parent, capture_output=True, text=True).stdout.strip()
    # LAYOUT_TREE names the tree when the build that is served was not made from the working tree as it stands
    tree = os.environ.get("LAYOUT_TREE") or git("rev-parse", "--short", "HEAD") + (" plus uncommitted changes" if git("status", "--porcelain", "--", "src", "public") else "")
    out = {"about": "Ceilings for tests/e2e/test_layout_ceilings.py: the empty bands over 96px and the narrow runs of each route and "
                    "width on the tree named below. A cell that is not listed has none. Generated, never typed: "
                    "LAYOUT_CEILINGS=write tests/run.sh test_layout_ceilings.py",
           "generated": datetime.date.today().isoformat(), "tree": tree, "widths": WIDTHS,
           "totals": {"six widths": six, "all widths": totals(cells, set(WIDTHS))}, "cells": {}}
    for r in ROUTES:
        for w in WIDTHS:
            c = cells[(r, w)]
            if c["gaps"] or c["narrow"]:
                out["cells"].setdefault(r, {})[str(w)] = {
                    "bands": [{k: g[k] for k in ("h", "from", "to", "above", "below")} for g in c["gaps"]],
                    "narrow": [{k: n[k] for k in ("h", "from", "to", "reach", "box")} for n in c["narrow"]]}
    CEILINGS.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(f"ok: wrote {CEILINGS.relative_to(TESTS.parent)} ({sum(len(v) for v in out['cells'].values())} cells listed, tree {tree})")
    raise SystemExit(0)

if worse:
    print("\n".join(worse))
    raise SystemExit(f"FAIL: {len(worse)} layout findings are worse than tests/layout_ceilings.json (tree {ceil.get('tree')}). {WHERE}")
if better:
    print(f"note: {len(better)} cells are better than their ceiling ({', '.join(better[:6])}{' ...' if len(better) > 6 else ''}); to lock that in: "
          "LAYOUT_CEILINGS=write tests/run.sh test_layout_ceilings.py")
print(f"ok: layout ceilings hold on {len(ROUTES) * len(WIDTHS)} cells (ceilings from tree {ceil.get('tree')}, {ceil.get('generated')})")
