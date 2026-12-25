from _lib import Browser, BASE, check

with Browser() as b:
    p = b.page(1440, 900)
    p.goto(BASE + "/")
    p.wait_for_load_state("networkidle")
    check(p.title() == "Mohd Bilal · Korean Studies and Digital Humanities", "home title")
    check(p.locator("h1.page-title").inner_text().strip() == "Mohd Bilal", "page title is the name")
    check(p.locator("a.btn--primary[href='/about/']").inner_text().strip().startswith("More details"), "hero button to About")
    check(p.locator(".hero-fig img[alt*='長恨']").count() == 1 and p.locator(".hero-fig .caption").count() == 1, "hero image with caption")
    hero = p.locator(".hero-fig img")
    check(hero.get_attribute("src") == "/janghan/assets/jh01-cover-emuseum.jpg", "hero is the e-Museum photograph")
    check(hero.evaluate("i => i.complete && i.naturalWidth > 0"), "hero image actually loads")
    cap = p.locator(".hero-fig .caption").inner_text()
    check("\uad6c14026" in cap and "National Museum of Korean Contemporary History" in cap,
          f"hero credits the holding museum and accession: {cap}")
    check(p.locator("section.band").count() >= 4, "at least four bands")
    check(p.locator(".pcard").count() == 5, "five project entries")
    check(p.locator(".pcard-counts > div").count() == 15, "every entry carries its counts")
    check(p.locator(".pcard-blurb").count() == 5, "every entry states its scope")
    check(p.evaluate("[...document.querySelectorAll('.card-row')].map(r => r.querySelectorAll(':scope > .pcard').length)") == [2, 3],
          "the entries sit in a row of two and a row of three, as on the projects page")
    check(p.locator(".pcard figure.pfig > figcaption.pcap").count() == 5 and p.locator(".pcard a").count() == 5,
          "every entry has a captioned plate and one link")
    check(p.locator("img[src^='/art/']").count() == 0, "no card image files: the plates are drawn from the data")
    check(p.locator("a.btn[href='/projects/']").inner_text().strip() == "View all projects »", "view all projects button")
    check(p.locator(".tile").count() >= 6, "news and talk tiles")
    # A tile with a destination is a link and answers the pointer. A tile without one (a talk) is text in a
    # box: not a link, no pointer cursor, and nothing moves or changes colour under the mouse.
    tiles = p.evaluate("""[...document.querySelectorAll('.tile')].map(t => ({link: t.matches('a[href]'),
        act: t.matches('a, button, [role], [tabindex], [onclick]'), cursor: getComputedStyle(t).cursor}))""")
    check(all(t["act"] == t["link"] and (t["cursor"] == "pointer") == t["link"] for t in tiles),
          f"a tile is a link with a pointer cursor only when it has a destination: {tiles}")
    plain, linked = p.locator(".tile:not(a)"), p.locator("a.tile[href]")
    check(linked.count() >= 3, "the news tiles are links")
    look = "e => { const s = getComputedStyle(e); return [s.borderTopColor, s.transform, s.backgroundColor, s.cursor]; }"
    for i in range(plain.count()):
        rest = plain.nth(i).evaluate(look)
        plain.nth(i).hover()
        p.wait_for_timeout(350)
        check(plain.nth(i).evaluate(look) == rest and rest[1] == "none", f"talk tile {i + 1} has no destination and does not answer the pointer: {rest}")
    yellow = p.evaluate("(() => { const d = document.createElement('i'); d.style.color = 'var(--yellow)'; document.body.append(d); const c = getComputedStyle(d).color; d.remove(); return c; })()")
    rest = linked.first.evaluate(look)
    linked.first.hover()
    p.wait_for_timeout(350)
    check(linked.first.evaluate(look)[0] == yellow and rest[0] != yellow, "a linked tile takes the yellow border under the pointer")
    p.mouse.move(0, 0)
    check(p.locator("header nav a[aria-current='page']").text_content().strip() == "Home", "Home is current")
    check(p.evaluate("getComputedStyle(document.querySelector('h1.page-title')).fontFamily").startswith('"Playfair Display Variable"'), "Playfair title")
    check(p.evaluate("getComputedStyle(document.body).fontFamily").startswith('"Mulish Variable"'), "Mulish body")
    # The hero lede is the one paragraph that leads the page: its size is the --t-lede token, not a literal.
    lede = p.evaluate("""(() => { const d = document.createElement('i'); d.style.fontSize = 'var(--t-lede)'; document.body.append(d);
        const t = getComputedStyle(d).fontSize; d.remove(); return [getComputedStyle(document.querySelector('.hero-text .intro')).fontSize, t]; })()""")
    check(lede[0] == lede[1] == "19px", f"the hero lede is set at the lede token, 19px: {lede}")
    # The three Latin text faces are preloaded so that the first paint is already set in them (no reflow when
    # they arrive). Two entries for one address would mean the preload and the stylesheet each fetched the file.
    pre = p.evaluate("[...document.querySelectorAll('link[rel=preload][as=font]')].map(l => l.href)")
    got = p.evaluate("performance.getEntriesByType('resource').map(e => e.name)")
    check(len(pre) == 3 and all(got.count(h) == 1 for h in pre), f"three Latin text faces preloaded, each fetched once: {pre}")
    check(p.evaluate("['Playfair Display Variable', 'Mulish Variable', 'Open Sans Variable'].every(f => [...document.fonts].some(x => x.family.replace(/[\"']/g, '') === f && x.status === 'loaded'))"),
          "each preloaded face is one the page uses")
    # hero stacks on tablet
    t = b.page(768, 1024)
    t.goto(BASE + "/")
    t.wait_for_load_state("networkidle")
    tx = t.evaluate("[document.querySelector('.hero-text').getBoundingClientRect().left, document.querySelector('.hero-fig').getBoundingClientRect().left]")
    check(round(tx[0]) == round(tx[1]), "hero stacks at 768px")
    check(b.errors == [], f"no console errors: {b.errors}")
