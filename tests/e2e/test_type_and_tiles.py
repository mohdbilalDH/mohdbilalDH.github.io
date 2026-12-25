"""Type steps, running text and the tile hover (DESIGN.md row for the 25 Dec 2026 token pass).

1. Heading order: a section heading (h2, --t-section) stays at least 1.2 times the largest title set under it
   (card title, figure title, h3, tile title) on a phone, a tablet and a desktop. Before this pass the h2 was
   20px on phones, under the 21px card titles, and 25px against 24px on tablets.
2. The longest section headings fit their box at 320px.
3. Running text wraps `pretty`, headings `balance`.
4. Tiles and the ways-in links lift 2px only where a pointer hovers; the border colour changes for everyone.
5. Housekeeping: the tokens removed as unused stay unused, and the files of this pass hold no pixel radius.
"""
import re
from pathlib import Path
from _lib import Browser, BASE, check

SRC = Path(__file__).resolve().parents[2] / "src"
PUBLIC = SRC.parent / "public"

UNDER = ".pcard-title, .fig-title, .tile-title, .ways-q, main h3"
STEP = """(sel) => {
  const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const size = (el) => parseFloat(getComputedStyle(el).fontSize);
  const section = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--t-section'));
  const under = [...document.querySelectorAll(sel)].filter(vis).map(size);
  const h2 = [...document.querySelectorAll('main h2')].filter(vis).map(size);
  return { section, under: under.length ? Math.max(...under) : 0, uses: h2.filter(s => s === section).length };
}"""
FITS = """() => {
  const de = document.documentElement;
  const wide = [...document.querySelectorAll('main h2')].filter(el => el.getBoundingClientRect().width > 0 && el.scrollWidth > el.clientWidth)
    .map(el => el.innerText.trim().slice(0, 40));
  return { over: de.scrollWidth - de.clientWidth, wide };
}"""
YELLOW = "getComputedStyle(document.documentElement).getPropertyValue('--yellow').trim()"


def rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lift(m):
    """The vertical move of a computed transform, in px (0 for none)."""
    if m in ("none", ""):
        return 0.0
    return float(m.strip("matrix()").split(",")[5])


with Browser() as b:
    # 1. heading order
    for width, height in ((390, 800), (768, 1024), (1280, 900)):
        p = b.page(width, height)
        for route in ("/", "/about/", "/projects/", "/projects/buddhist-bridges/", "/projects/kcci-heritage/"):
            p.goto(BASE + route)
            p.wait_for_load_state("load")
            m = p.evaluate(STEP, UNDER)
            check(m["uses"] > 0, f"{route} at {width}: a section heading is set in --t-section ({m['section']}px)")
            check(m["under"] > 0 and m["section"] >= 1.2 * m["under"],
                  f"{route} at {width}: section heading {m['section']}px is at least 1.2 times the largest title under it ({m['under']}px)")
        p.context.close()

    # 2. the longest section headings at 320
    p = b.page(320, 800)
    for route in ("/projects/", "/projects/hallyu-indian-press/", "/projects/hallyu-india-events/", "/projects/buddhist-bridges/data/"):
        p.goto(BASE + route)
        p.wait_for_load_state("load")
        m = p.evaluate(FITS)
        check(m["wide"] == [] and m["over"] <= 0, f"{route} at 320: every section heading fits its box and the page does not scroll sideways: {m}")
    p.context.close()

    # 3. running text and headings
    p = b.page(1280, 900)
    p.goto(BASE + "/projects/buddhist-bridges/")
    p.wait_for_load_state("load")
    wrap = "(sel) => { const el = document.querySelector(sel); const cs = getComputedStyle(el); return cs.textWrapStyle || cs.textWrap; }"
    check(p.evaluate(wrap, "main .prose p") == "pretty", "a paragraph of project prose wraps pretty")
    check(p.evaluate(wrap, "main h2") == "balance" and p.evaluate(wrap, "main h1") == "balance", "h1 and h2 wrap balanced")
    p.goto(BASE + "/projects/")
    p.wait_for_load_state("load")
    check(p.evaluate(wrap, "main .lede") == "pretty", "the lede of the projects page wraps pretty")
    p.goto(BASE + "/projects/kcci-heritage/")
    p.wait_for_load_state("load")
    check(p.evaluate(wrap, "main h4") == "balance", "h4 wraps balanced")

    # 4. hover: a mouse lifts the tile, a touch screen only colours its border
    yellow = rgb(p.evaluate(YELLOW))
    for route, sel, edge in (("/", "a.tile", "borderTopColor"), ("/projects/buddhist-bridges/", ".ways-grid a", "borderTopColor")):
        p.goto(BASE + route)
        p.wait_for_load_state("load")
        check(p.evaluate("matchMedia('(hover: hover) and (pointer: fine)').matches"), f"{route}: the desktop page has a hovering pointer")
        el = p.locator(sel).first
        el.scroll_into_view_if_needed()
        check(lift(el.evaluate("e => getComputedStyle(e).transform")) == 0, f"{sel} at rest is not moved")
        el.hover()
        p.wait_for_timeout(450)
        got = el.evaluate(f"e => [getComputedStyle(e).transform, getComputedStyle(e).{edge}]")
        check(lift(got[0]) == -2 and got[1] == yellow, f"{sel} under a mouse lifts 2px and its border turns yellow: {got}")
        p.mouse.move(0, 0)

    touch = b.browser.new_context(viewport={"width": 390, "height": 800}, has_touch=True, is_mobile=True)
    t = touch.new_page()
    for route, sel, edge in (("/", "a.tile", "borderTopColor"), ("/projects/buddhist-bridges/", ".ways-grid a", "borderTopColor")):
        t.goto(BASE + route)
        t.wait_for_load_state("load")
        check(not t.evaluate("matchMedia('(hover: hover) and (pointer: fine)').matches"), f"{route}: the touch page has no hovering pointer")
        el = t.locator(sel).first
        el.scroll_into_view_if_needed()
        el.hover()  # what a tap leaves behind: :hover stays on the element
        t.wait_for_timeout(450)
        got = el.evaluate(f"e => [e.matches(':hover'), getComputedStyle(e).transform, getComputedStyle(e).{edge}]")
        check(got[0] and lift(got[1]) == 0 and got[2] == yellow, f"{sel} on a touch screen keeps its place and its border turns yellow: {got}")
    touch.close()

    check(b.errors == [], f"no console errors: {b.errors}")

# 5. housekeeping (reads the source, no browser)
REMOVED = ("--fade", "--card-pad", "--card-h", "--t-card", "--navy-deep", "--accent-tint", "--on-accent", "--t-meta")
texts = {f: f.read_text(encoding="utf-8", errors="replace") for root in (SRC, PUBLIC) for f in root.rglob("*")
         if f.is_file() and f.suffix in {".astro", ".css", ".ts", ".js", ".mjs", ".svg", ".html"}}
for token in REMOVED:
    hits = [f.relative_to(SRC.parent).as_posix() for f, t in texts.items() if re.search(r"(?<![\w-])" + re.escape(token) + r"(?![\w-])", t)]
    check(hits == [], f"{token} was removed from tokens.css as unused and nothing names it: {hits}")
tokens = (SRC / "styles" / "tokens.css").read_text()
for token in ("--r-mark", "--ease-mark", "--r-pill", "--r-tile", "--r-card"):
    check(re.search(re.escape(token) + r"\s*:", tokens), f"{token} is declared in tokens.css")
MINE = ["styles/base.css", "components/Tile.astro", "components/WaysIn.astro", "components/Button.astro"]
for rel in MINE:
    t = re.sub(r"/\*.*?\*/", "", (SRC / rel).read_text(), flags=re.S)
    lit = re.findall(r"border(?:-[a-z]+){0,2}-radius\s*:\s*[^;}]*\d+px", t)
    check(lit == [], f"{rel} takes every radius from a token: {lit}")
