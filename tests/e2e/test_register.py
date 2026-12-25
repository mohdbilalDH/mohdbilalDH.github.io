from _lib import Browser, BASE, check

with Browser() as b:
    p = b.page()
    p.goto(BASE + "/projects/buddhist-bridges/explore/")
    p.wait_for_load_state("networkidle")
    count = p.locator("#reg-count")
    inp = p.locator("#reg-search")
    check(count.inner_text().strip() == "43 of 43 mediators", "initial count")
    inp.fill("hye")
    check(count.inner_text().startswith("5 of 43"), "filtered count")
    inp.fill("zzzz")
    check(p.locator("#reg-empty").is_visible() and "zzzz" in p.locator("#reg-empty").inner_text(), "empty state names the query")
    p.locator("#reg-clear").click()
    check(count.inner_text().strip() == "43 of 43 mediators" and p.evaluate("document.activeElement.id") == "reg-search", "clear restores and refocuses")
    first = lambda: p.locator("#reg-table tbody tr[data-row]:not([hidden]) td.name").first.inner_text().strip()
    p.locator("#reg-table th button[data-sort='name']").click()
    asc = first()
    p.locator("#reg-table th button[data-sort='name']").click()
    desc = first()
    check(asc != desc and p.locator("#reg-table th[aria-sort='descending']").count() == 1, "name sort toggles with aria-sort")
    p.locator("#reg-table th button[data-sort='start']").click()
    check(p.locator("#reg-table th[aria-sort='ascending']").count() == 1, "date sort ascending")
    # Records are pages now, not dialogs: the row and its name cell go to the same URL.
    row = p.locator("#reg-table tbody tr[data-row]:not([hidden])").first
    href = row.locator("td.name a").get_attribute("href")
    check(href.startswith("/projects/buddhist-bridges/people/P-"), "name cell links to a person page")
    row.click()
    p.wait_for_url("**/people/**", timeout=5000)
    check(p.url.endswith(href), "row click lands on that person page")
    check(p.locator(".recordcite, .cite").count() >= 1, "the person page carries a citation")
    check(b.errors == [], f"no console errors: {b.errors}")

# ——— a name typed without its marks finds its row; the field on a phone ———
# The names are McCune-Reischauer, with breves and apostrophes that a plain keyboard does not type.
# The forms tried here are made from what the register itself holds: no other spelling is tested,
# because none is in the data.
import unicodedata


def plain(s):
    """A name as a plain keyboard types it: no breve, no macron, no apostrophe."""
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).replace("'", "").lower()


with Browser() as b:
    p = b.page()
    p.goto(BASE + "/projects/buddhist-bridges/explore/")
    p.wait_for_load_state("networkidle")
    inp = p.locator("#reg-search")
    count = p.locator("#reg-count")
    rows = p.evaluate("""() => [...document.querySelectorAll('#reg-table tr.reg-row')].map((r) => (
        {id: r.dataset.person, name: r.dataset.name, hangul: r.cells[1].textContent.trim()}))""")
    n = len(rows)
    check(n == 43, f"the register holds 43 rows ({n})")
    marked = [r["name"] for r in rows if plain(r["name"]) != r["name"].lower()]
    check(len(marked) >= 20, f"the check is not empty: {len(marked)} names carry a mark")
    shown = "(id) => !document.querySelector(`tr.reg-row[data-person='${id}']`).hidden"
    missed = {"plain": [], "capitals": [], "marked": [], "curled": [], "hangul": []}
    for r in rows:
        forms = {"plain": plain(r["name"]), "capitals": plain(r["name"]).upper(), "marked": r["name"],
                 "curled": r["name"].replace("'", "’")}
        if r["hangul"]:
            forms["hangul"] = r["hangul"]
        for kind, q in forms.items():
            inp.fill(q)
            if not p.evaluate(shown, r["id"]):
                missed[kind].append(r["name"])
    check(missed["plain"] == [], f"all {n} names are found when typed without their marks: {missed['plain']}")
    check(missed["capitals"] == [], f"and in capitals: {missed['capitals']}")
    check(missed["marked"] == [], f"a name typed with its marks still finds its row: {missed['marked']}")
    check(missed["curled"] == [], f"a curled apostrophe, as a phone types it, finds the name: {missed['curled']}")
    check(missed["hangul"] == [], f"the Hangul form still finds its row: {missed['hangul']}")

    # the count line and the empty state read as before, in the words that were typed
    inp.fill("wonhyo")
    check(count.inner_text().strip() == f"1 of {n} mediators match “wonhyo”", "the count line echoes what was typed")
    check(p.locator("#reg-table tr.reg-row:not([hidden]) td.name").all_inner_texts() == ["Wŏnhyo"], "“wonhyo” leaves the one row, Wŏnhyo")
    inp.fill("hye")
    check(count.inner_text().startswith(f"5 of {n}"), "a part-word counts the rows it counted before")
    with_apostrophe = sum(1 for r in rows if "'" in r["name"])
    inp.fill("'")
    check(count.inner_text().startswith(f"{with_apostrophe} of {n}"), "an apostrophe alone matches only the names that have one")
    # a query that carries a mark is held to it: it shows the rows whose own text contains it, the rule
    # the register had before, so "ch'" does not widen to every "ch" and "ŏ" does not widen to every "o"
    held = p.evaluate("() => [...document.querySelectorAll('#reg-table tr.reg-row')].map((r) => r.dataset.search)")
    wide = []
    for mark in ("ch'", "t'", "'", "ŏ", "ŭ", "ā", "ŏn", "wŏn", "hyech'o"):
        inp.fill(mark)
        got = p.locator("#reg-table tr.reg-row:not([hidden])").count()
        want = sum(1 for h in held if mark in h)
        if want == 0 or got != want:
            wide.append((mark, got, want))
    check(wide == [], f"a query typed with a mark shows the rows it showed before, no more: {wide}")
    inp.fill("ch’")
    curled = p.locator("#reg-table tr.reg-row:not([hidden])").count()
    inp.fill("ch'")
    check(curled == p.locator("#reg-table tr.reg-row:not([hidden])").count() > 0, "a curled apostrophe counts as the straight one")
    inp.fill("ch")
    check(p.locator("#reg-table tr.reg-row:not([hidden])").count() > curled, "without the apostrophe, “ch” also finds the aspirated names")
    inp.fill("wonhyoo")
    empty = p.locator("#reg-empty").inner_text()
    check(p.locator("#reg-empty").is_visible() and "No mediators match “wonhyoo”" in empty and "era code" in empty, "the empty state names the query")

    # the query in the address is restored on load, folded the same way
    q = b.page()
    q.goto(BASE + "/projects/buddhist-bridges/explore/?q=wonhyo")
    q.wait_for_load_state("networkidle")
    check(q.locator("#reg-search").input_value() == "wonhyo" and q.locator("#reg-count").inner_text().strip() == f"1 of {n} mediators match “wonhyo”"
          and q.locator("#reg-table tr.reg-row:not([hidden]) td.name").all_inner_texts() == ["Wŏnhyo"], "?q=wonhyo restores the result")

    # the placeholder counts the register; the field is 16px under a finger and 15px with a mouse
    inp.fill("")
    check(inp.get_attribute("placeholder") == f"Search the {n} mediators…", "the placeholder states the number of rows")
    size = "(() => { const i = document.getElementById('reg-search'); return [parseFloat(getComputedStyle(i).fontSize), i.getBoundingClientRect().height]; })()"
    check(p.evaluate(size) == [15, 44], f"with a mouse the search field is 15px in a 44px box: {p.evaluate(size)}")
    for w in (320, 390):
        ctx = b.browser.new_context(viewport={"width": w, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
        t = ctx.new_page()
        t.goto(BASE + "/projects/buddhist-bridges/explore/")
        t.wait_for_load_state("networkidle")
        check(t.evaluate("matchMedia('(pointer: coarse)').matches"), f"{w}: the page sees a coarse pointer")
        fs, h = t.evaluate(size)
        check(fs >= 16 and h == 44, f"{w}: under a finger the search field is at least 16px, still 44px high ({fs}px, {h}px)")
        check(t.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{w}: no sideways scroll")
        ctx.close()
    check(b.errors == [], f"no console errors: {b.errors}")
