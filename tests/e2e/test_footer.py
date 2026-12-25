"""The site footer on every page, and the head of the Contact page (25 Dec 2026).

Footer. The invitation and the rights note are sentences to be read, so they start on the content edge
like all other running text; they were the only centred text on the site. Below 900px they stack with
the hairline between them. From 900px they are two tracks, 7fr and 5fr with the column gutter
(--gap-col) between: the invitation left, the note right, their first lines on one baseline, and the
copyright row one --s-3 step under the taller of the two.
On /contact/ the footer leaves the invitation out: the page's own lede and factsheet already carry it
and the address. The sentence about data pages stays on every page, and so does the email icon in the bar.

Contact. The page head has no eyebrow (it restated the h1), so the h1 starts where the h1 of About does."""
from _lib import Browser, BASE, check

GEOM = """() => {
  const q = s => document.querySelector(s), box = e => e.getBoundingClientRect();
  const wrap = q('.site-footer .wrap'), ws = getComputedStyle(wrap), wb = box(wrap);
  const contact = q('.site-footer .contact'), note = q('.site-footer .note'), lead = q('.site-footer .lead');
  // A zero-size inline block at the start of a paragraph sits on the baseline of its first line.
  const baseline = el => { const s = document.createElement('span'); s.style.cssText = 'display:inline-block;width:0;height:0';
    el.insertBefore(s, el.firstChild); const y = box(s).bottom; s.remove(); return y; };
  const c = box(contact), n = box(note), ls = getComputedStyle(lead);
  return {
    left: wb.left + parseFloat(ws.paddingLeft), right: wb.right - parseFloat(ws.paddingRight),
    align: [getComputedStyle(contact).textAlign, getComputedStyle(note).textAlign],
    contact: [c.left, c.right, c.top, c.bottom], note: [n.left, n.right, n.top, n.bottom],
    display: ls.display, gap: parseFloat(ls.columnGap), tracks: ls.gridTemplateColumns.split(' ').map(parseFloat),
    colGap: parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--gap-col')),
    rule: getComputedStyle(q('.site-footer .lead .hairline')).display,
    baselines: [baseline(contact), baseline(note)],
    copyTop: box(q('.site-footer .copy')).top,
    step: parseFloat(getComputedStyle(contact).marginBottom),
    over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""
text = lambda page, sel: " ".join(page.locator(sel).inner_text().split())

with Browser() as b:
    for route in ("/", "/projects/", "/contact/"):
        for width in (320, 390, 768, 899, 900, 1024, 1440, 1920):
            p = b.page(width, 900)
            p.goto(BASE + route)
            p.wait_for_load_state("networkidle")
            p.evaluate("document.fonts.ready")
            g = p.evaluate(GEOM)
            at = f"{route} at {width}"
            check(g["over"] <= 0, f"{at}: no sideways scroll ({g['over']}px)")
            check(all(a in ("start", "left") for a in g["align"]), f"{at}: footer text is left-aligned ({g['align']})")
            check(abs(g["contact"][0] - g["left"]) <= 0.5, f"{at}: the footer's first sentence starts on the content edge")
            check(g["contact"][1] <= g["right"] + 0.5 and g["note"][1] <= g["right"] + 0.5, f"{at}: neither block passes the content edge")
            if width >= 900:
                check(g["display"] == "grid" and len(g["tracks"]) == 2 and abs(g["tracks"][0] / g["tracks"][1] - 7 / 5) < 0.01,
                      f"{at}: two tracks, 7fr and 5fr ({g['tracks']})")
                check(g["gap"] == g["colGap"], f"{at}: the tracks are the column gutter apart ({g['gap']}px)")
                check(abs(g["note"][0] - (g["left"] + g["tracks"][0] + g["gap"])) <= 0.5, f"{at}: the rights note starts on the second track")
                check(abs(g["baselines"][0] - g["baselines"][1]) <= 0.5, f"{at}: both first lines sit on one baseline ({g['baselines']})")
                check(g["rule"] == "none", f"{at}: no rule between two blocks that sit side by side")
            else:
                check(abs(g["note"][0] - g["left"]) <= 0.5 and g["note"][2] >= g["contact"][3], f"{at}: stacked, the note under the first block on the same edge")
                check(g["rule"] != "none", f"{at}: stacked, a hairline parts the two blocks")
            under = g["copyTop"] - max(g["contact"][3], g["note"][3])
            check(abs(under - g["step"]) <= 1, f"{at}: the copyright row is one step ({g['step']}px) under the blocks above it ({under:.1f}px)")
            p.context.close()

    DATA = "Each project's data page carries its version, licence and citation."
    p = b.page(1440, 900)
    for route in ("/", "/about/", "/projects/", "/cv/", "/projects/buddhist-bridges/"):
        p.goto(BASE + route)
        p.wait_for_load_state("networkidle")
        foot = text(p, ".site-footer .contact")
        check(foot.startswith("If you work on adjacent questions") and foot.endswith(DATA), f"{route}: the footer carries the invitation and the data-page sentence")
        check(p.locator(".site-footer .contact a[href^='mailto:']").count() == 1, f"{route}: the invitation links the address")
        lines = p.locator(".site-footer .contact a").evaluate_all("as => as.map(a => getComputedStyle(a).textDecorationLine)")
        check(len(lines) == 2 and all(l == "underline" for l in lines), f"{route}: both links in the footer's sentences are underlined ({lines})")
    p.goto(BASE + "/contact/")
    p.wait_for_load_state("networkidle")
    check(text(p, ".site-footer .contact") == DATA, "/contact/: the footer keeps only the data-page sentence")
    check(p.locator(".site-footer .contact a[href^='mailto:']").count() == 0, "/contact/: the footer does not repeat the address in a sentence")
    check(p.locator("body").inner_text().count("adjacent questions") == 1, "/contact/: the invitation is said once on the page")
    check(p.locator("main a[href^='mailto:']").count() == 1 and p.locator(".site-footer .bar a[href^='mailto:']").count() == 1,
          "/contact/: the address is in the factsheet, and the email icon stays in the footer bar")
    check(p.locator(".site-footer .contact a[href='/projects/']").count() == 1, "/contact/: the data-page link is still there")
    check(p.locator(".site-footer .contact a").evaluate("a => getComputedStyle(a).textDecorationLine") == "underline", "/contact/: the data-page link is underlined")

    # Contact: no eyebrow above the h1, which starts where the h1 of About starts.
    for width in (390, 1440):
        tops = []
        for route in ("/about/", "/contact/"):
            q = b.page(width, 900)
            q.goto(BASE + route)
            q.wait_for_load_state("networkidle")
            q.evaluate("document.fonts.ready")
            if route == "/contact/":
                check(q.locator("main .eyebrow").count() == 0, f"/contact/ at {width}: no eyebrow above the h1")
                check(q.locator("main .page-head > :first-child").evaluate("e => e.tagName") == "H1", f"/contact/ at {width}: the page head opens with the h1")
            tops.append(q.locator("h1").evaluate("e => e.getBoundingClientRect().top + scrollY"))
            q.context.close()
        check(abs(tops[0] - tops[1]) <= 0.5, f"at {width} the h1 of Contact starts where the h1 of About starts ({tops})")
    check(b.errors == [], f"no console errors: {b.errors}")
