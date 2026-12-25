# 長恨 1927: the edition is part of this site, its text is in the HTML, and its rights rules hold.
import re
from _lib import Browser, BASE, check

with Browser() as b:
    p = b.page()
    p.goto(BASE + "/janghan/")
    p.wait_for_load_state("networkidle")
    labels = [a.strip() for a in p.locator(".jh-bar nav a").all_text_contents()]
    check(labels == ["Overview", "Read", "People", "Places", "Reception", "Material", "Essays", "Method & data"], f"edition sections: {labels}")
    check(p.locator("header nav a").count() == 6, "the site header is still there: one site, not two")
    fam = p.evaluate("getComputedStyle(document.body).fontFamily")
    check(fam.startswith('"Mulish Variable"'), f"edition inherits the site body face ({fam})")
    check("\uad6c14026" in p.locator(".hero__cover figcaption").inner_text(), "cover credited to the museum with its accession number")

    # the reader: every record of issue 1 listed, text in the HTML, doubt marked
    p.goto(BASE + "/janghan/read/")
    check(p.locator(".jh-ledger a.jh-row").count() >= 69, "contents list every record of issue 1")
    p.goto(BASE + "/janghan/read/jh01-004/")
    check("\u5275\u520a" in p.locator("h1").inner_text(), "item page shows the printed title")
    check(len(p.locator(".item-text").inner_text()) > 500, "item text is in the page")
    check(p.locator("a[href='/janghan/people/kim-wolson/']").count() >= 1, "byline links to a person record")
    check(p.locator(".jh-ev").count() >= 1, "the identification carries its grade")
    p.goto(BASE + "/janghan/read/jh01-066/")
    check(p.locator(".jh-unc").count() > 5 and p.locator(".jh-gap").count() > 5, "uncertain and illegible characters are marked")

    # the bundled Old-Hangul font joins conjoining jamo into one syllable block
    p.goto(BASE + "/janghan/read/jh01-003/")
    p.evaluate("document.fonts.load(\"400 18px 'JH Old Hangul'\", '\u112f\u1162')")
    p.wait_for_function("[...document.fonts].some(f => f.family.includes('JH Old Hangul') && f.status === 'loaded')", timeout=8000)
    widths = p.evaluate("""(() => { const m = (t) => { const s = document.createElement('span'); s.style.cssText = 'font:400 40px var(--f-jh-han);position:absolute;white-space:nowrap'; s.textContent = t; document.querySelector('.jh').appendChild(s); const w = s.getBoundingClientRect().width; s.remove(); return w; }; return [m('\u112f\u1162'), m('\ub54c'), m('\u112d\u1161')]; })()""")
    check(abs(widths[0] - widths[1]) < 3 and abs(widths[2] - widths[1]) < 3, f"old-Hangul clusters render as one syllable ({widths})")

    # whole issue on one page; register of doubt; page strip
    p.goto(BASE + "/janghan/read/issue-1/")
    check(p.locator(".whole section").count() >= 69, "whole-issue page carries every record")
    p.goto(BASE + "/janghan/read/doubt/")
    check(p.locator(".dr").count() > 20 and p.locator(".dr .jh-unc, .dr .jh-gap").count() > 300, "register of doubt lists the marked readings")
    p.goto(BASE + "/janghan/read/")
    check(p.locator(".strip__c").count() >= 120, "page strip has a cell per scanned page")
    p.fill("#q", "\ubb38\ud654\ub38d\uc2dc\uc124")  # 문화뎍시설: in the body of the founding statement, in no title
    p.wait_for_selector("#ledger li:not([hidden]) .hit:not([hidden])", timeout=8000)
    check(0 < p.locator("#ledger li:not([hidden])").count() < 10, "full-text search finds a phrase from the body")

    # search reaches issue 2's text; its rows stay hidden until then
    p.goto(BASE + "/janghan/read/")
    check(p.locator('#ledger li[data-issue="2"]:visible').count() == 0, "issue 2 rows hidden before a search")
    p.locator("#q").focus(); p.locator("#q").fill("\uc544\ubca0\ub9c8\ub9ac\uc57c")
    p.wait_for_selector('#ledger li[data-issue="2"]:visible', timeout=8000)
    check(p.locator("#ledger li:visible").count() >= 1, "full-text search finds issue 2 text")
    # reading aids: a translated record offers the version switch, with its warning
    p.goto(BASE + "/janghan/read/jh02-021/")
    check(p.locator(".jt-pick input").count() == 4 and p.locator(".jt-warn").count() == 2, "translated record offers 1927 / modern / English / parallel")
    p.locator(".jt-pick label", has_text="English").first.click()
    check(p.locator(".jt-e").first.is_visible() and not p.locator(".jt-o").first.is_visible(), "English view replaces the 1927 text")

    # rights (D28): each text awaiting permission is published under its notice and credit, or withdrawn, as its flag in
    # 13_permission_pending.csv says (read back from the published pending.json, so a withdrawal needs no test change)
    pend = {r["key"]: r for r in p.request.get(BASE + "/janghan/data/v2/pending.json").json()}
    data = p.request.get(BASE + "/janghan/data/v2/items.json").json()
    rec = {i["id"]: i for v in data.values() for i in v}
    for route, key in [("/janghan/read/jh01-035/", "jh01.035"), ("/janghan/read/jh01-052/", "s077-song"), ("/janghan/read/jh02-021/", "jh02")]:
        pub = pend[key]["flag"] == "PUBLISH WITH NOTICE"
        resp = p.goto(BASE + route)
        if key == "jh02" and not pub:
            check(resp.status == 404, f"{route}: withdrawn, no page")
            continue
        note = p.locator(f'.jh-pending[data-pending="{key}"]')
        if pub:
            check(note.count() == 1 and "copyright permission pending" in note.inner_text().lower() and "Source:" in note.inner_text(), f"{route}: permission notice with source credit")
            check(len(p.locator(".item-text").inner_text()) > 600, f"{route}: the text is published in full")
        else:
            check(note.count() == 0 and "not reproduced" in p.locator(".item-text").inner_text().lower(), f"{route}: withdrawn")
    for key, r in pend.items():
        shown = [rec[i] for i in r["items"] if not rec[i].get("withheld")]
        if r["flag"] == "PUBLISH WITH NOTICE":
            check(all(key in i.get("pending", []) and i.get("blocks") for i in shown), f"download: {key} carries its text and its pending key")
    held = [i for i in rec.values() if i.get("withheld")]
    check(all(bl["kind"] in ("title", "byline", "caption") for i in held for bl in i.get("blocks", [])), "the download withholds withheld texts")
    for r in ["/janghan/read/jh01-004/", "/janghan/material/", "/janghan/"]:
        p.goto(BASE + r)
        srcs = p.evaluate("[...document.querySelectorAll('main img')].map(i => i.getAttribute('src'))")
        # no inner page of the magazine: only the museum's covers and credited period images (D20, DESIGN 81)
        check(all(s.endswith("-cover-emuseum.jpg") or s.startswith("/janghan/assets/press/") for s in srcs), f"{r}: only the museum's covers and credited period images are shown ({srcs})")
    p.goto(BASE + "/janghan/reception/")
    check(p.locator(".clip img").count() >= 5 and p.locator(".clip figcaption").first.inner_text().count("국립중앙도서관") == 1, "reception shows credited clippings")

    # evidence pages
    p.goto(BASE + "/janghan/people/")
    check(p.locator(".net svg a").count() >= 10, "ties diagram drawn")
    check(p.locator(".jh-ledger a.jh-row").count() == 43, "every person record listed, the unidentified included")
    p.goto(BASE + "/janghan/people/kim-popae/")
    check("unidentified" in p.locator(".jh-kicker").inner_text().lower(), "the publisher of record is shown as unidentified")
    p.goto(BASE + "/janghan/places/")
    check(p.locator(".gz li").count() == 38 and p.locator(".plot svg a").count() >= 15, "gazetteer and plot rendered")
    check(p.request.get(BASE + "/janghan/assets/keijo-1922-centre.jpg").status == 200 and "public domain" in p.locator(".plot figcaption").inner_text(), "1922 base map served and credited")
    p.goto(BASE + "/janghan/reception/")
    check(p.locator(".tl li").count() >= 7 and p.locator("#not-searched").count() == 1, "reception records and the unsearched log")
    p.goto(BASE + "/janghan/method/")
    for i in ["sources", "marks", "machine", "rights", "limits", "data", "cite"]:
        check(p.locator(f"section#{i}").count() == 1, f"method page has #{i}")
    check(p.request.get(BASE + "/janghan/data/v2/janghan-1927-01.tei.xml").status == 200, "TEI file served")

    # old addresses still land somewhere sensible
    for old, new in [("/projects/janghan/", "/janghan/"), ("/janghan/contents.html", "/janghan/read/"), ("/janghan/item/jh01.a01.html", "/janghan/read/")]:
        p.goto(BASE + old)
        p.wait_for_url("**" + new, timeout=5000)
        check(p.url.endswith(new), f"{old} redirects to {new}")

    # focus rings (WCAG 1.4.11): a ring is at least 3:1 against the ground it is drawn on. On a night band the
    # vermilion ring of the paper would be 2.53:1, so there the ring takes the band's text colour; a paper slip set
    # on the band (the figure kit's readout) and every paper and leaf band keep the vermilion ring.
    RING = """() => {
      const e = document.activeElement;
      if (!e || e === document.body) return null;
      const rgb = (s) => s.match(/[\\d.]+/g).map(Number);
      const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
      let n = e.parentElement, ground = null;   // the ring lies outside the element, on the nearest painted ancestor
      while (n && !ground) { const c = rgb(getComputedStyle(n).backgroundColor); if (c.length < 4 || c[3] > 0) ground = c; n = n.parentElement; }
      const cs = getComputedStyle(e), r = e.getBoundingClientRect(), a = lum(rgb(cs.outlineColor)), g = lum(ground || [255, 255, 255]);
      return { key: [e.tagName, e.getAttribute('href') || '', Math.round(r.x), Math.round(r.y + scrollY)].join('|'), name: (e.textContent || '').trim().slice(0, 24),
        night: !!e.closest('.jh-band--night'), slip: !!e.closest('.fk-tip'), jh: !!e.closest('.jh'), seen: e.matches(':focus-visible'),
        ring: cs.outlineColor, solid: cs.outlineStyle === 'solid' && parseFloat(cs.outlineWidth) >= 2, ratio: (Math.max(a, g) + 0.05) / (Math.min(a, g) + 0.05) };
    }"""
    p.goto(BASE + "/janghan/")
    p.wait_for_load_state("networkidle")
    ink = p.evaluate("(() => { const s = document.createElement('span'); s.style.color = 'var(--jh-vermilion-ink)'; document.querySelector('.jh').appendChild(s); const c = getComputedStyle(s).color; s.remove(); return c; })()")
    stops = []
    for _ in range(200):
        p.keyboard.press("Tab")
        f = p.evaluate(RING)
        if not f or (stops and f["key"] == stops[0]["key"]):
            break
        stops.append(f)
    night = [f for f in stops if f["night"] and not f["slip"]]
    low = [(f["name"], round(f["ratio"], 2)) for f in night if not (f["seen"] and f["solid"] and f["ratio"] >= 3)]
    check(len(night) >= 10 and low == [], f"/janghan/: every focus ring on a night band is 3:1 or better against the band ({len(night)} stops; under: {low[:5]})")
    paper = [f for f in stops if f["jh"] and not f["night"]]
    off = [(f["name"], f["ring"]) for f in paper if not (f["seen"] and f["solid"] and f["ring"] == ink and f["ratio"] >= 3)]
    check(len(paper) >= 10 and off == [], f"/janghan/: on paper and leaf the ring is still the vermilion ink, 3:1 or better ({len(paper)} stops; off: {off[:5]})")
    # A readout pinned with a finger adds a link and the Previous and Next buttons to the night band. The link is on
    # the paper slip. On a phone the two buttons stand on a strip of their own; where the readout is not docked (a
    # touch screen wider than a phone) they stand on the band itself.
    for w, h in [(390, 844), (820, 1100)]:
        touch = b.browser.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=w < 768)
        tp = touch.new_page()
        tp.goto(BASE + "/janghan/")
        tp.wait_for_load_state("networkidle")
        mark = tp.locator("#year .fk-plot:visible .year__m").first
        mark.scroll_into_view_if_needed()
        mark.tap()
        tp.wait_for_selector("#year .fk-tip.fk-open .fk-tip-a")
        pinned = {}
        for _ in range(10):
            tp.keyboard.press("Tab")
            f = tp.evaluate(RING)
            if f and f["night"] and (f["slip"] or f["name"] in ("Previous", "Next")):
                pinned[f["name"]] = f
        low = [(n, round(f["ratio"], 2)) for n, f in pinned.items() if not (f["seen"] and f["solid"] and f["ratio"] >= 3)]
        check(len(pinned) == 3 and low == [], f"/janghan/ @ {w}px, readout pinned: its link and the two step buttons have a ring of 3:1 or better ({[(n, round(f['ratio'], 2)) for n, f in pinned.items()]})")
        touch.close()
    # the other page with a night band: nothing on it takes focus today; if that changes, the same floor holds
    p.goto(BASE + "/janghan/material/")
    p.wait_for_load_state("networkidle")
    stops = []
    for _ in range(200):
        p.keyboard.press("Tab")
        f = p.evaluate(RING)
        if not f or (stops and f["key"] == stops[0]["key"]):
            break
        stops.append(f)
    low = [(f["name"], round(f["ratio"], 2)) for f in stops if f["jh"] and not (f["seen"] and f["solid"] and f["ratio"] >= 3)]
    check(len(stops) >= 30 and low == [], f"/janghan/material/: every focus ring of the edition is 3:1 or better against its ground ({len(stops)} stops; under: {low[:5]})")

    # the search box is 16px under a finger: below that, Safari on a phone zooms the page when the box takes focus
    touch = b.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    tp = touch.new_page()
    tp.goto(BASE + "/janghan/read/")
    coarse, size, tall = tp.evaluate("(() => { const c = getComputedStyle(document.querySelector('#q')); return [matchMedia('(pointer: coarse)').matches, parseFloat(c.fontSize), parseFloat(c.height)]; })()")
    check(coarse and size >= 16 and tall >= 44, f"search box under a finger is 16px or more and 44px high ({size}px, {tall}px)")
    touch.close()
    p.goto(BASE + "/janghan/read/")
    fine, size, tall = p.evaluate("(() => { const c = getComputedStyle(document.querySelector('#q')); return [matchMedia('(pointer: fine)').matches, parseFloat(c.fontSize), parseFloat(c.height)]; })()")
    check(fine and size == 15 and tall >= 44, f"with a mouse the search box keeps its 15px ({size}px, {tall}px)")

    # every table of the edition has an accessible name, taken from a heading or a caption that is on the page
    NAMES = """() => [...document.querySelectorAll('main table')].map((t) => {
      const by = (t.getAttribute('aria-labelledby') || '').split(/\\s+/).filter(Boolean).map((i) => document.getElementById(i));
      const named = by.length > 0 && by.every((h) => h && /^H[1-6]$/.test(h.tagName) && h.textContent.trim());
      return [t.className, named || !!t.querySelector(':scope > caption')?.textContent.trim() || !!(t.getAttribute('aria-label') || '').trim()];
    })"""
    tables = []
    for r in ["/janghan/", "/janghan/read/", "/janghan/read/jh01-004/", "/janghan/read/doubt/", "/janghan/people/", "/janghan/people/kim-popae/", "/janghan/places/",
              "/janghan/reception/", "/janghan/material/", "/janghan/essays/", "/janghan/essays/who-made-it/", "/janghan/essays/whose-words/",
              "/janghan/essays/organ-of-four-guilds/", "/janghan/method/"]:
        p.goto(BASE + r)
        got = p.evaluate(NAMES)
        tables += [c for c, _ in got]
        check(all(ok for _, ok in got), f"{r}: every table has an accessible name ({got})")
    check({"cl", "count", "ties"} <= set(tables), f"the claims table, the count and the ties table were among them ({tables})")
    for r, cls, head in [("/janghan/essays/", "cl", "claims-h"), ("/janghan/essays/whose-words/", "count", "count-h"), ("/janghan/people/", "ties", "ties-h")]:
        p.goto(BASE + r)
        name = p.evaluate(f"document.getElementById(document.querySelector('main table.{cls}').getAttribute('aria-labelledby')).textContent.trim()")
        check(len(name) > 3 and p.get_by_role("table", name=name, exact=True).count() == 1, f"{r}: table.{cls} is named by its heading ({name!r})")

    # an essay's byline prints the date its own page passes to the layout
    for r in ["/janghan/essays/who-made-it/", "/janghan/essays/whose-words/", "/janghan/essays/organ-of-four-guilds/"]:
        p.goto(BASE + r)
        by = p.locator(".jh-head .jh-note").inner_text()
        check(re.search(r" · [A-Z][a-z]+ \d{4} · ", by) is not None, f"{r}: byline carries a month and a year ({by[:40]!r})")

    check(b.errors == [], f"no console errors: {b.errors}")
    check(b.bad_requests() == [], f"no failed resource loads: {b.bad_requests()[:5]}")
