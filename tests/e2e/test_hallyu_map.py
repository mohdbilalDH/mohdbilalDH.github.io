# The Hallyu events register's map instrument: it loads its data, clusters, filters by year and by
# organiser, searches by place, lists every record for the keyboard, keeps its state in the address,
# and renders on the explore page at full height. Runtime-injected markup is styled globally.
import re
from _lib import Browser, BASE, check

with Browser() as b:
    p = b.page()
    p.goto(BASE + "/projects/hallyu-india-events/")
    p.wait_for_load_state("networkidle")
    p.wait_for_function("document.querySelector('.hm-status') && /mapped occurrences/.test(document.querySelector('.hm-status').textContent)", timeout=20000)
    status = p.locator(".hm-status").inner_text()
    check("of 577 mapped occurrences" in status, f"the register loaded in full ({status})")
    check(p.locator(".hm-clw").count() >= 5, f"records cluster at the India view ({p.locator('.hm-clw').count()})")
    # the base map is drawn from Natural Earth's India point-of-view release, and the land is actually visible
    check(p.locator(".leaflet-tile").count() == 0, "no tile server is used")
    india = p.locator("path.hm-land--in").first.bounding_box()
    check(india and india["width"] > 150 and india["height"] > 150, f"India is drawn at the India view ({india})")
    check(p.locator("path.hm-land").count() >= 10, "the neighbouring countries are drawn")
    check(p.locator(".hm-lbl--city").count() >= 4, "the busiest cities are named")
    check("Natural Earth" in p.locator(".leaflet-control-attribution").inner_text(), "the boundaries are attributed")
    check(p.locator(".hm-pill").count() >= 4, "the toolbar carries its four tools")
    check(p.locator("#map details.fig-table tbody tr").count() >= 30, "the figure's table lists every city")

    # legend opens, lists the six marks, and closes on Escape
    p.locator(".hm-pill[data-panel='legend']").click()
    check(p.locator(".hm-panel[aria-label='Legend']").is_visible(), "legend panel opens")
    sw = p.locator(".hm-panel[aria-label='Legend'] .hm-sw").first.bounding_box()
    check(sw and sw["width"] >= 12 and sw["height"] >= 12, f"legend swatches are rendered, not collapsed ({sw})")
    p.keyboard.press("Escape")
    check(p.locator(".hm-panel[aria-label='Legend']").is_hidden(), "Escape closes the panel")

    # a year alone, then the organiser filter, both reflected in the address
    p.locator(".hm-yr[data-year='2019']").click()
    check("for 2019;" in p.locator(".hm-status").inner_text(), "selecting a year narrows the map to it")
    check("from=2019" in p.url and "to=2019" in p.url, f"the year is in the address ({p.url})")
    p.locator(".hm-pill[data-panel='filters']").click()
    p.locator(".hm-radio input[value='commercial']").check()
    n = int(p.locator(".hm-status b").first.inner_text())
    check(0 < n < 20, f"commercial K-pop in 2019 is a small set ({n})")
    check("who=commercial" in p.url, "the organiser filter is in the address")
    p.locator(".hm-pill.hm-pill--ghost").click()
    check("of 577 mapped" in p.locator(".hm-status").inner_text() and "from=" not in p.url, "reset restores the default view and address")

    # search by place, keyboard-first
    p.locator(".hm-pill[data-panel='find']").click()
    p.keyboard.type("imph")
    p.wait_for_timeout(200)
    opts = p.locator(".hm-opt")
    check(opts.count() >= 2 and "Imphal" in opts.first.inner_text(), f"search finds the place ({opts.count()} matches)")
    p.keyboard.press("ArrowDown")
    p.keyboard.press("Enter")
    p.wait_for_timeout(1500)
    check(p.evaluate("document.querySelector('[data-hallyu-map]').hallyuMap.map.getZoom()") >= 10, "choosing a place zooms to it")

    # the list is the keyboard route: every record, each opening its full detail
    p.locator(".hm-pill[data-panel='list']").click()
    rows = p.locator(".hm-list tbody tr")
    check(rows.count() >= 100, f"the list carries the selection ({rows.count()} rows)")
    rows.first.locator("button").click()
    p.wait_for_timeout(300)
    check(p.locator(".hm-list .hm-detail .hm-rec h4").count() == 1, "a row opens its record with sources")
    check(p.locator(".hm-list .hm-detail .hm-rec-src a").count() >= 1, "the record cites at least one source")
    size = p.evaluate("getComputedStyle(document.querySelector('.hm-list .hm-detail .hm-rec h4')).fontFamily")
    check("Playfair" in size, f"the record panel is styled by the site's tokens ({size})")

    # a record link resolves on the explore page and opens that record
    e = b.page()
    e.goto(BASE + "/projects/hallyu-india-events/explore/?id=HI-2019-0066")
    e.wait_for_load_state("networkidle")
    e.wait_for_function("document.querySelector('.leaflet-popup .hm-rec')", timeout=20000)
    check("Diphu" in e.locator(".leaflet-popup .hm-rec").inner_text(), "the explore page opens the record named in the address")
    h = e.evaluate("document.querySelector('.hm-map').getBoundingClientRect().height")
    check(h >= 480, f"the explore map fills the viewport ({h}px)")
    check(e.locator("h1").inner_text().startswith("Hallyu Events in India"), "the sheet under the map names the project")

    # phone: the map comes first and nothing overflows
    m = b.page(375, 812)
    m.goto(BASE + "/projects/hallyu-india-events/")
    m.wait_for_load_state("networkidle")
    m.wait_for_function("document.querySelector('.hm-status') && /mapped/.test(document.querySelector('.hm-status').textContent)", timeout=20000)
    sw_, iw = m.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    check(sw_ <= iw, f"no horizontal overflow at 375px ({sw_} <= {iw})")
    check(m.evaluate("document.querySelector('.hm-map').getBoundingClientRect().height") >= 400, "the map keeps its height on a phone")

    # the status line counts against the data file the map draws: "of N" is every mapped occurrence in it,
    # whichever of the two switches beside the years is on, and a switch adds at most its own records
    q = b.page()
    q.goto(BASE + "/projects/hallyu-india-events/")
    q.wait_for_load_state("networkidle")
    q.wait_for_function("document.querySelector('.hm-status') && /mapped occurrences/.test(document.querySelector('.hm-status').textContent)", timeout=20000)
    data = q.evaluate("fetch('/data/hallyu-india-events/events.geojson').then((r) => r.json()).then((g) => ({ n: g.features.length, pre: g.features.filter((f) => f.properties.pre_register).length, add: g.features.filter((f) => f.properties.addendum).length }))")

    def counts(pg):
        found = re.search(r"(\d+) of (\d+) mapped occurrences", pg.locator(".hm-status").inner_text())
        return (int(found.group(1)), int(found.group(2))) if found else (None, None)

    shown, of = counts(q)
    check(of == data["n"] and 0 < shown < of, f"the status line counts against every mapped occurrence in the data file ({shown} of {of}; the file has {data['n']})")
    for key, label in (("pre", "before 2012"), ("add", "addendum")):
        chip = q.locator(".hm-tl-extra .hm-chip", has_text=label)
        chip.click()
        more, of_on = counts(q)
        check(of_on == data["n"] and shown <= more <= shown + data[key] and f"{key}=1" in q.url, f"with the '{label}' switch on: {more} of {of_on}, at most {data[key]} more than {shown}")
        chip.click()
    check(counts(q) == (shown, of), "with both switches off again the default numbers are back")

    # a record opened on a phone fits inside the map, with its close button in reach
    for w, hgt in ((320, 800), (390, 844)):
        ph = b.page(w, hgt)
        ph.goto(BASE + "/projects/hallyu-india-events/")
        ph.wait_for_load_state("networkidle")
        ph.wait_for_function("document.querySelector('.hm-status') && /mapped/.test(document.querySelector('.hm-status').textContent)", timeout=20000)
        ph.evaluate("document.querySelector('.hm-stage').scrollIntoView({ block: 'start', behavior: 'instant' })")
        ph.evaluate("document.querySelector('[data-hallyu-map]').hallyuMap.select('HI-2019-0066')")
        ph.wait_for_function("document.querySelector('.leaflet-popup .hm-rec')", timeout=20000)
        ph.wait_for_timeout(1200)
        fit = ph.evaluate("""() => {
            const box = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
            const map = box('.hm-map'), pop = box('.leaflet-popup-content-wrapper'), x = box('.leaflet-popup-close-button');
            const inside = (a) => a[0] >= map[0] - 0.5 && a[1] >= map[1] - 0.5 && a[2] <= map[2] + 0.5 && a[3] <= map[3] + 0.5;
            const at = document.elementFromPoint((x[0] + x[2]) / 2, (x[1] + x[3]) / 2);
            return { pop: inside(pop), close: inside(x), reach: !!at && !!at.closest('.leaflet-popup-close-button'), w: Math.round(pop[2] - pop[0]), map: Math.round(map[2] - map[0]) };
        }""")
        check(fit["pop"], f"at {w}px an open record fits inside the map ({fit['w']}px in a {fit['map']}px map)")
        check(fit["close"] and fit["reach"], f"at {w}px the record's close button is inside the map and nothing covers it")
        ph.locator(".leaflet-popup-close-button").click()
        ph.wait_for_timeout(500)      # the popup fades out before it is removed
        check(ph.locator(".leaflet-popup").count() == 0, f"at {w}px the close button closes the record")
        sw_, iw = ph.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw_ <= iw, f"no horizontal overflow at {w}px after a record was opened ({sw_} <= {iw})")
    # ---------- DESIGN row 108: room held on the explore page, touch areas, stacking, the finder ----------
    EXPLORE = BASE + "/projects/hallyu-india-events/explore/"
    PROJECT = BASE + "/projects/hallyu-india-events/"
    BUILT = "document.querySelector('.hm-status') && /mapped/.test(document.querySelector('.hm-status').textContent)"

    def fresh(w, hgt, url, hold=None, touch=False, init=None):
        """A page in a context of its own (cold cache), optionally with one request held back or a touch screen."""
        opts = dict(viewport={"width": w, "height": hgt})
        if touch:
            opts.update(has_touch=True, is_mobile=True, device_scale_factor=2)
        ctx = b.browser.new_context(**opts)
        pg = ctx.new_page()
        if init:
            pg.add_init_script(init)
        if hold:
            pg.route(hold, lambda r: r.abort())
        pg.goto(url, wait_until="load")
        if not hold:
            pg.wait_for_function(BUILT, timeout=20000)
        return ctx, pg

    # 1. The explore page holds the instrument's room before its script runs, so the sheet under it does
    #    not move. Lab measure, as in test_layout_shift.py: three fresh loads, the median, at most 0.1.
    SHIFTS = """window.__shifts = []; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__shifts.push(e.value); }).observe({ type: 'layout-shift', buffered: true });"""
    for w, hgt in ((390, 844), (1440, 900)):
        scores = []
        for _ in range(3):
            ctx = b.browser.new_context(viewport={"width": w, "height": hgt})
            pg = ctx.new_page()
            pg.add_init_script(SHIFTS)
            pg.goto(EXPLORE, wait_until="load")
            pg.wait_for_function(BUILT, timeout=20000)   # the years and the status line are written when the register arrives
            pg.wait_for_timeout(700)
            scores.append(round(sum(pg.evaluate("window.__shifts")), 4))
            ctx.close()
        check(sorted(scores)[1] <= 0.1, f"explore page @ {w}px: layout shift {sorted(scores)[1]} (three loads: {scores}) is at most 0.1")
    #    The room held is never taller than the built instrument (no empty band is left under it), at every width looked at.
    SIZES = """() => { const host = document.querySelector('[data-hallyu-map]'), q = (s) => host.querySelector(s).getBoundingClientRect().height;
        return { host: host.getBoundingClientRect().height, floor: parseFloat(getComputedStyle(host).minHeight), stage: q('.hm-stage'), years: q('.hm-timeline') }; }"""
    built = {}
    for w, hgt in ((320, 568), (390, 844), (768, 1024), (1024, 768), (1440, 900), (1500, 900), (1920, 1080)):
        ctx, pg = fresh(w, hgt, EXPLORE)
        g = built[w] = pg.evaluate(SIZES)
        ctx.close()
        check(g["stage"] + 200 <= g["floor"] <= g["host"] + 0.5, f"explore page @ {w}px: the room held ({g['floor']:.0f}px) covers the stage and the years and is no taller than the built instrument ({g['host']:.0f}px, stage {g['stage']:.0f}px)")
    #    Before the script runs the room is there and shows the outlines of the stage and of the years, at the stage's built height;
    #    if the register cannot be loaded, the stage says so and no room is kept under it.
    for w, hgt in ((390, 844), (1440, 900)):
        ctx, pg = fresh(w, hgt, EXPLORE, hold="**/map.js")
        pg.wait_for_timeout(300)
        pre = pg.evaluate("""() => { const host = document.querySelector('[data-hallyu-map]'), a = getComputedStyle(host, '::before'), z = getComputedStyle(host, '::after');
            return { built: host.classList.contains('hm'), host: host.getBoundingClientRect().height, floor: parseFloat(getComputedStyle(host).minHeight), stage: parseFloat(a.height), years: parseFloat(z.height), line: parseFloat(a.borderTopWidth) }; }""")
        ctx.close()
        g = built[w]
        check(not pre["built"] and abs(pre["host"] - pre["floor"]) <= 0.5 and abs(pre["floor"] - g["floor"]) <= 0.5, f"explore page @ {w}px: with the script held back the host already holds its room ({pre['host']:.0f}px)")
        check(abs(pre["stage"] - g["stage"]) <= 0.5 and pre["line"] == 1 and 100 <= pre["years"] <= g["years"], f"explore page @ {w}px: the held room outlines the stage at its built height ({pre['stage']:.0f}px) and the years ({pre['years']:.0f}px)")
        ctx, pg = fresh(w, hgt, EXPLORE, hold="**/events.geojson")
        pg.wait_for_function("document.querySelector('.hm-notice a')", timeout=20000)
        lost = pg.evaluate("""() => { const host = document.querySelector('[data-hallyu-map]');
            return { host: host.getBoundingClientRect().height, stage: host.querySelector('.hm-stage').getBoundingClientRect().height, outline: getComputedStyle(host.querySelector('.hm-timeline'), '::before').content }; }""")
        ctx.close()
        check(lost["host"] - lost["stage"] <= 40 and lost["outline"] == "none", f"explore page @ {w}px: when the register cannot be loaded no room is kept under the stage ({lost['host'] - lost['stage']:.0f}px)")

    #    With scripting off the host holds its one paragraph, 320px at least as before: no room is held and nothing is outlined.
    for w, hgt in ((390, 844), (1440, 900)):
        ctx = b.browser.new_context(viewport={"width": w, "height": hgt}, java_script_enabled=False)
        pg = ctx.new_page()
        pg.goto(EXPLORE, wait_until="load")
        off = pg.evaluate("""() => { const host = document.querySelector('[data-hallyu-map]');
            return { host: host.getBoundingClientRect().height, floor: getComputedStyle(host).minHeight, a: getComputedStyle(host, '::before').content, z: getComputedStyle(host, '::after').content }; }""")
        ctx.close()
        check(off["floor"] == "320px" and off["host"] <= 320.5 and off["a"] == "none" and off["z"] == "none", f"explore page @ {w}px: with scripting off the host holds its paragraph and no more (floor {off['floor']}, {off['host']:.0f}px high, no outline)")

    # 2. On a touch screen each pill keeps its 40px box and takes a 44px hit area; the hit areas of two wrapped rows do not meet.
    TOUCH = """() => { const host = document.querySelector('[data-hallyu-map]');
        // the toolbar is put clear of the sticky section nav, which lies over the map's top edge otherwise (check 3)
        const nav = document.querySelector('.pnav');
        host.scrollIntoView({ block: 'start', behavior: 'instant' }); window.scrollBy({ top: -((nav ? nav.getBoundingClientRect().height : 0) + 24), behavior: 'instant' });
        const pills = [...host.querySelectorAll('.hm-pill:not([hidden])')], rects = pills.map((el) => el.getBoundingClientRect());
        const on = (el, x, y) => { const t = document.elementFromPoint(x, y); return !!t && (t === el || el.contains(t)); };
        const mid = (r) => r.left + r.width / 2;
        const tops = [...new Set(rects.map((r) => Math.round(r.top)))].sort((a, b) => a - b);
        const gaps = tops.slice(1).map((t, i) => { const upper = rects.filter((r) => Math.round(r.top) === tops[i]); const bottom = Math.max(...upper.map((r) => r.bottom));
            return { gap: Math.round((t - bottom) * 10) / 10, taken: pills.filter((el, k) => on(el, mid(rects[k]), (bottom + t) / 2)).length }; });
        return { coarse: matchMedia('(pointer: coarse)').matches, rows: tops.length, gaps, over: document.documentElement.scrollWidth - innerWidth,
            // the hit area is the pill's ::after; a point is read to about a pixel, so it is tried 1.5px outside the box (inside the area) and 3.5px outside (beyond it)
            pills: pills.map((el, k) => ({ drawn: rects[k].height, area: parseFloat(getComputedStyle(el, '::after').height), above: on(el, mid(rects[k]), rects[k].top - 1.5), below: on(el, mid(rects[k]), rects[k].bottom + 1.5), beyond: on(el, mid(rects[k]), rects[k].top - 3.5) || on(el, mid(rects[k]), rects[k].bottom + 3.5) })) }; }"""
    for name, url in (("project", PROJECT), ("explore", EXPLORE)):
        for w, hgt in ((320, 568), (390, 844)):
            ctx, pg = fresh(w, hgt, url, touch=True)
            pg.wait_for_timeout(400)
            t = pg.evaluate(TOUCH)
            check(t["coarse"] and len(t["pills"]) >= 4 and all(abs(x["drawn"] - 40) <= 0.5 for x in t["pills"]), f"{name} page @ {w}px, touch: the {len(t['pills'])} pills are drawn 40px high in {t['rows']} rows")
            check(all(abs(x["area"] - 44) <= 0.5 and x["above"] and x["below"] and not x["beyond"] for x in t["pills"]), f"{name} page @ {w}px, touch: each pill has a 44px hit area ({sorted({x['area'] for x in t['pills']})}px), hit above and below its box and no further")
            check(t["rows"] >= 2 and all(x["gap"] >= 4.5 and x["taken"] == 0 for x in t["gaps"]), f"{name} page @ {w}px, touch: the hit areas of wrapped rows do not meet ({[x['gap'] for x in t['gaps']]}px between the boxes, 4px taken by the hit areas)")
            pg.locator(".hm-pill[data-panel='find']").click()
            size = pg.evaluate("getComputedStyle(document.querySelector('.hm-find input[type=search]')).fontSize")
            check(size == "16px" and t["over"] <= 0, f"{name} page @ {w}px, touch: the find field is 16px, so iOS does not zoom the page on focus ({size})")
            ctx.close()
    mouse = q.evaluate("""() => { const el = document.querySelector('.hm-pill'); el.closest('.hm-toolbar').querySelector('[data-panel=find]').click();
        return [getComputedStyle(el, '::after').content, getComputedStyle(document.querySelector('.hm-find input[type=search]')).fontSize]; }""")
    check(mouse == ["none", "14px"], f"with a mouse the pills are their drawn box and the find field keeps 14px ({mouse})")
    q.keyboard.press("Escape")

    # 3. The instrument's layers stay under the page's sticky section nav, and its own panel, popup and zoom buttons stay over its map.
    STACK = """async () => { const host = document.querySelector('[data-hallyu-map]'), nav = document.querySelector('.pnav'), stage = host.querySelector('.hm-stage');
        const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
        const who = (x, y) => { const el = document.elementFromPoint(x, y); return !el ? 'nothing' : el.closest('.pnav') ? 'nav' : el.closest('.hm-panel') ? 'panel' : el.closest('.hm-toolbar') ? 'toolbar' : el.closest('.leaflet-popup') ? 'popup' : el.closest('.leaflet-control') ? 'control' : el.closest('.hm-stage') ? 'map' : 'page'; };
        const abs = (el) => { const r = el.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top + scrollY, cy: r.top + scrollY + r.height / 2, h: r.height }; };
        const spread = (a, z, n) => Array.from({ length: n }, (_, i) => a + (z - a) * (i + 0.5) / n);
        // the page is put so that the given height on the page lies on the nav's middle line; what is on top along that line
        const under = async (y, xs) => { scrollTo({ top: 0, behavior: 'instant' }); const h = nav.getBoundingClientRect().height;
            scrollTo({ top: Math.round(y - h / 2), behavior: 'instant' }); await sleep(250);
            const r = nav.getBoundingClientRect(); return xs.filter((x) => x > r.left + 1 && x < r.right - 1).map((x) => who(x, r.top + r.height / 2)); };
        const out = { sticky: getComputedStyle(nav).position };
        const pills = [...host.querySelectorAll('.hm-pill:not([hidden])')].map(abs);
        out.toolbar = await under(pills[0].cy, pills.map((p) => (p.left + p.right) / 2));
        const zoom = abs(host.querySelector('.leaflet-control-zoom')); out.zoom = await under(zoom.cy, [(zoom.left + zoom.right) / 2]);
        const s = abs(stage); out.map = await under(s.cy, spread(s.left + 4, s.right - 4, 12));
        scrollTo({ top: Math.round(s.top - 140), behavior: 'instant' }); await sleep(150);
        host.querySelector('.hm-pill[data-panel="filters"]').click(); await sleep(300);
        const panel = host.querySelector('.hm-panel:not([hidden])'), p = abs(panel);
        out.panel = await under(p.top + Math.min(60, p.h / 2), spread(p.left + 6, p.right - 6, 8));
        scrollTo({ top: Math.round(s.top - 140), behavior: 'instant' }); await sleep(250);
        const pr = panel.getBoundingClientRect(); out.panelOverMap = who(pr.left + pr.width / 2, pr.top + Math.min(60, pr.height / 2));
        host.querySelector('.hm-pill[data-panel="filters"]').click(); await sleep(300);
        const zr = host.querySelector('.leaflet-control-zoom-in').getBoundingClientRect(); out.zoomOverMap = who(zr.left + zr.width / 2, zr.top + zr.height / 2);
        return out; }"""
    for w, hgt in ((390, 844), (1440, 900)):
        ctx, pg = fresh(w, hgt, PROJECT)
        pg.wait_for_timeout(500)
        st = pg.evaluate(STACK)
        on_top = {k: (st[k].count("nav"), len(st[k])) for k in ("toolbar", "zoom", "map", "panel")}
        check(st["sticky"] == "sticky" and all(n == of and of > 0 for n, of in on_top.values()), f"project page @ {w}px: scrolled under the sticky section nav, the nav is on top of the toolbar row, the zoom buttons, the map and an open panel (points with the nav on top: {on_top})")
        check(st["panelOverMap"] == "panel" and st["zoomOverMap"] == "control", f"project page @ {w}px: the open panel and the zoom buttons are still on top of the map ({st['panelOverMap']}, {st['zoomOverMap']})")
        pg.evaluate("document.querySelector('.hm-stage').scrollIntoView({ block: 'start', behavior: 'instant' }); document.querySelector('[data-hallyu-map]').hallyuMap.select('HI-2019-0066')")
        pg.wait_for_function("document.querySelector('.leaflet-popup .hm-rec')", timeout=20000)
        pg.wait_for_timeout(1200)
        pop = pg.evaluate("""() => { const r = document.querySelector('.leaflet-popup-content-wrapper').getBoundingClientRect(); const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!el && !!el.closest('.leaflet-popup'); }""")
        check(pop, f"project page @ {w}px: an open record is still on top of the map")
        ctx.close()

    # 4. The finder reads a query as a keyboard types it: a hyphen for the titles' dashes, straight quotes for curly ones,
    #    letters without their marks. A sample of the register's own titles, each one also still found as written.
    FIND = """async () => { const host = document.querySelector('[data-hallyu-map]');
        host.querySelector('.hm-pill[data-panel="find"]').click(); await new Promise((r) => setTimeout(r, 300));
        const input = host.querySelector('.hm-find input[type="search"]'), ul = host.querySelector('.hm-find ul');
        const finds = (query, title) => { input.value = query; input.dispatchEvent(new Event('input', { bubbles: true })); return [...ul.querySelectorAll('.hm-opt')].some((o) => o.textContent.includes(title)); };
        const g = await fetch('/data/hallyu-india-events/events.geojson').then((r) => r.json());
        const titles = g.features.map((f) => f.properties.title_en);
        const kinds = { dash: (s) => s.replace(/[\\u2010-\\u2015\\u2212]/g, '-'), quote: (s) => s.replace(/[\\u2018\\u2019]/g, "'").replace(/[\\u201C\\u201D]/g, '"'), mark: (s) => s.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').normalize('NFC') };
        const out = {};
        for (const [kind, plain] of Object.entries(kinds)) {
            const pool = titles.filter((t) => plain(t) !== t && finds(t, t));          // set with the character, and within the default filters
            const step = Math.max(1, Math.floor(pool.length / 12)), sample = pool.filter((_, i) => i % step === 0).slice(0, 12);
            out[kind] = { pool: pool.length, sample: sample.length, typed: sample.filter((t) => finds(plain(t), t)).length, upper: sample.filter((t) => finds(plain(t).toUpperCase(), t)).length, written: sample.filter((t) => finds(t, t)).length };
        }
        out.none = finds('zz-none-zz', '') ? 'rows' : ul.textContent.trim();
        return out; }"""
    fd = q.evaluate(FIND)
    for kind, label in (("dash", "a hyphen typed for the title's dash"), ("quote", "straight quotes typed for curly ones"), ("mark", "letters typed without their marks")):
        r = fd[kind]
        # the register's titles are full of dashes, so that sample may not be empty; the other two kinds are rarer
        check(r["sample"] >= (1 if kind == "dash" else 0) and r["typed"] == r["sample"] == r["upper"], f"the finder: {label} finds the record ({r['typed']} of {r['sample']} sampled titles; {r['pool']} such titles within the default filters)")
        check(r["written"] == r["sample"], f"the finder: the same {r['sample']} titles are still found as written")
    check(fd["none"] == "Nothing matches within the current filters.", "the finder: a query that matches nothing still says so")
    check(b.errors == [], f"no console errors: {b.errors}")
    check(b.bad_requests() == [], f"no failed resource loads: {b.bad_requests()[:5]}")
