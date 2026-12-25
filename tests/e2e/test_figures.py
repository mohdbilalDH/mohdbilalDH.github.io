# The interactive figures added to the project pages must work, and must work from the keyboard.
from _lib import Browser, BASE, check

with Browser() as b:
    # --- Buddhist Bridges: the network slices switch and light ---
    n = b.page()
    n.goto(BASE + "/projects/buddhist-bridges/")
    n.wait_for_load_state("networkidle")
    check(n.locator(".nw-mode").count() == 2, "two period slices")
    check(n.locator("[data-panel='b2'] circle").count() == 9, "Koryŏ circle has nine records")
    check(n.locator("[data-panel='b6']").is_hidden(), "the modern web starts hidden")
    n.locator(".nw-mode[data-slice='b6']").click()
    check(n.locator("[data-panel='b6']").is_visible(), "switching shows the modern web")
    node = n.locator("[data-panel='b6'] .nw-node").first
    node.hover()
    check(n.locator(".nw-edge.lit").count() >= 1, "hovering a record lights its ties")
    check(n.locator("#silence svg").count() == 1, "the silence is drawn with its excluded candidates")
    check(n.locator("#silence details.fig-table tbody tr").count() >= 5, "excluded candidates are tabulated")

    # every data table of the argument page has a name, and six take it from their figure's title
    tables = n.evaluate("""() => [...document.querySelectorAll('main figure table')].map((t) => {
      const fig = t.closest('figure'), title = fig.querySelector('.fig-title');
      const by = (t.getAttribute('aria-labelledby') || '').split(/\\s+/).filter(Boolean).map((i) => document.getElementById(i));
      return {fig: fig.id, caption: !!t.querySelector('caption'), ids: by.length, missing: by.filter((e) => !e).length,
              by: by.filter(Boolean).map((e) => e.textContent.trim()).join(' '), title: title ? title.textContent.trim() : ''};
    })""")
    unnamed = [t["fig"] for t in tables if not (t["caption"] or t["by"])]
    check(len(tables) >= 6 and unnamed == [], f"each of the {len(tables)} data tables on the Buddhist Bridges page has a name: {unnamed}")
    titled = [t for t in tables if t["ids"]]
    check(sorted(t["fig"] for t in titled) == ["direction", "mechanisms", "networks", "residents", "routes", "silence"]
          and all(t["missing"] == 0 and t["by"] == t["title"] != "" for t in titled),
          f"six tables are named by their figure's title, word for word: {[(t['fig'], t['by'][:30]) for t in titled]}")

    # the two slice buttons: drawn at 40px (DESIGN row 70), a 44px press area under a finger, the two areas apart
    press_js = """() => [...document.querySelectorAll('#networks .nw-mode')].map((e) => {
      e.scrollIntoView({block: 'center', behavior: 'instant'});  // the page scrolls smoothly by default; the measurement needs the element in place now
      const r = e.getBoundingClientRect(), cx = r.left + r.width / 2;
      const on = (y) => { const h = document.elementFromPoint(cx, y); return h === e || (!!h && e.contains(h)); };
      let up = 0, down = 0;
      while (up < 12 && on(r.top - up - 0.5)) up++;
      while (down < 12 && on(r.bottom + down + 0.5)) down++;
      return {drawn: r.height, press: r.height + up + down, top: r.top + scrollY - up, bottom: r.bottom + scrollY + down, left: r.left, right: r.right};
    })"""
    press = n.evaluate(press_js)
    check(len(press) == 2 and all(abs(x["drawn"] - 40) < 0.6 and x["press"] < 42 for x in press),
          f"with a mouse the slice buttons are 40px, drawn and pressed: {[(x['drawn'], x['press']) for x in press]}")
    for w in (320, 390):
        ctx = b.browser.new_context(viewport={"width": w, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
        t = ctx.new_page()
        t.goto(BASE + "/projects/buddhist-bridges/")
        t.wait_for_load_state("networkidle")
        press = t.evaluate(press_js)
        check(len(press) == 2 and all(abs(x["drawn"] - 40) < 0.6 for x in press), f"{w}: slice buttons still drawn at 40px: {[x['drawn'] for x in press]}")
        check(all(x["press"] >= 44 for x in press), f"{w}: each slice button takes a press area of at least 44px: {[x['press'] for x in press]}")
        a, c = press
        apart = a["right"] <= c["left"] or c["right"] <= a["left"] or a["bottom"] <= c["top"] or c["bottom"] <= a["top"]
        check(apart, f"{w}: the two press areas do not meet: {press}")
        first = t.evaluate("""() => { const m = [...document.querySelectorAll('#networks .nw-mode')]; const below = m[m.length - 1].getBoundingClientRect().bottom;
          const next = [...document.querySelectorAll('#networks a[href], #networks [tabindex], #networks button:not(.nw-mode)')].filter((e) => e.getClientRects().length && e.getBoundingClientRect().top >= below - 1)
            .map((e) => e.getBoundingClientRect().top - below); return next.length ? Math.min(...next) : 99; }""")
        check(first >= 2, f"{w}: the first control under the buttons starts clear of their press area ({first}px below)")
        t.locator(".nw-mode[data-slice='b6']").tap()
        check(t.locator(".nw-mode[data-slice='b6']").get_attribute("aria-pressed") == "true", f"{w}: a tap still switches the slice")
        ctx.close()

    # --- Hallyu: the print series and its annotations ---
    h = b.page()
    h.goto(BASE + "/projects/hallyu-indian-press/")
    h.wait_for_load_state("networkidle")
    txt = h.locator("#series").inner_text()
    for phrase in ["2018", "2017", "partial"]:
        check(phrase in txt, f"series figure annotates {phrase}")
    rows = h.locator("#series details.fig-table tbody tr")
    check(rows.count() == 22, f"series table has one row per year plus a total ({rows.count()})")
    check("4,796" in h.locator("main").inner_text() or "4796" in h.locator("main").inner_text(), "print total stated")
    # isolating a paper recomputes the stack without rescaling the axis
    shown = lambda: h.locator("#hs-total").inner_text()
    all_shown = shown()
    h.locator(".hs-toggle input[data-paper='TOI']").uncheck()
    check(shown() != all_shown, f"hiding a paper recomputes the total ({all_shown} -> {shown()})")
    top = h.evaluate("getComputedStyle(document.querySelector('#series svg')).height")
    h.locator(".hs-toggle input[data-paper='IE']").uncheck()
    # the last visible paper is refused rather than allowed to empty the chart, so click it
    # directly: uncheck() would throw on a state that deliberately does not change
    h.locator(".hs-toggle input[data-paper='HT']").click()
    check(h.locator(".hs-toggle input[data-paper='HT']").is_checked(), "the last visible paper cannot be hidden")
    check(h.evaluate("getComputedStyle(document.querySelector('#series svg')).height") == top, "the axis does not rescale")
    # the annotations describe whole-year totals, so they recede while a paper is hidden
    h.wait_for_timeout(350)  # let the 200ms opacity transition settle before measuring
    faded = h.evaluate("getComputedStyle(document.querySelector('.hs-anno')).opacity")
    check(float(faded) < 0.5, f"annotations recede on a partial selection ({faded})")
    h.locator(".hs-toggle input[data-paper='TOI']").check()
    h.locator(".hs-toggle input[data-paper='IE']").check()
    h.wait_for_timeout(350)
    check(float(h.evaluate("getComputedStyle(document.querySelector('.hs-anno')).opacity")) == 1.0,
          "annotations return when every paper is shown")
    check("all three papers" in h.locator("#hs-total").inner_text(), "the readout names the full selection")
    check(b.errors == [], f"no console errors: {b.errors}")
    check(b.errors == [], f"no console errors: {b.errors}")
