# Person records are pages, not modals: linkable, citable and indexable.
from _lib import Browser, BASE, check

with Browser() as b:
    p = b.page()
    p.goto(BASE + "/projects/buddhist-bridges/people/P-0001/")
    p.wait_for_load_state("networkidle")
    check(p.locator("h1").inner_text().strip().startswith("Hyech'o"), "person page names the mediator")
    check(p.locator(".ident").inner_text().strip().startswith("P-0001"), "record id on the page")
    check(p.locator(".rec dt").count() >= 6, "record fields rendered")
    check(p.locator(".srclist li").count() >= 5, "sources listed with the record")
    check(p.locator(".ap b").inner_text().strip().lower().startswith("reading the grades"), "confidence legend beside the grades")
    cite = p.locator(".cite").inner_text()
    check("P-0001" in cite and "accessed" in cite, "citation string with accessed date")
    check("10.5281/zenodo.22770860" in cite, "the record citation carries the dataset DOI")
    check("v3.0.0" in cite, "the record citation names the released version")
    check(p.locator(".sideways a").count() >= 2, "sideways links into the rest of the record")
    check(p.evaluate("document.querySelectorAll('dialog#person-dialog').length") == 0, "no person dialog anywhere")

    # the register links to the page
    r = b.page()
    r.goto(BASE + "/projects/buddhist-bridges/explore/")
    r.wait_for_load_state("networkidle")
    href = r.locator(".reg-row .name a").first.get_attribute("href")
    check(href.startswith("/projects/buddhist-bridges/people/"), "register name links to the person page")

    # the argument page keeps its chronology and links into records
    a = b.page()
    a.goto(BASE + "/projects/buddhist-bridges/")
    a.wait_for_load_state("networkidle")
    check(a.locator("figure").count() >= 4, "figures on the argument page")
    check(a.locator("a[href^='/projects/buddhist-bridges/people/']").count() >= 2, "prose links to person pages")
    a.locator("button.era-tab[data-era='B2']").click()
    check(a.locator("#era-panel svg g.life").count() >= 1, "era panel renders lifelines")
    check(b.errors == [], f"no console errors: {b.errors}")

# ——— the heading sets one name in up to three scripts ———
# The text is the record's: the romanised name, then the Hangul and the hanja where the record has
# them, each character as the data holds it (the page's own JSON-LD carries the same three). Between
# two forms the text has a comma that is not drawn; every Korean form is marked as Korean; and on a
# phone a form is not cut inside a word and a form that starts a line starts at the heading's edge.
import json

HEAD = """() => {
  const h = document.querySelector('.person-head h1');
  const hr = h.getBoundingClientRect();
  const first = h.firstChild;                       // the romanised name, a text node
  const rg = document.createRange(); rg.selectNodeContents(first);
  const nameLines = [...rg.getClientRects()].map((r) => ({t: r.top, b: r.bottom, l: r.left, r: r.right}));
  const spans = [...h.querySelectorAll('span.hangul, span.hanja')].map((s) => {
    const r = s.getBoundingClientRect(), cs = getComputedStyle(s);
    return {cls: s.className.split(' ')[0], lang: s.getAttribute('lang'), text: s.textContent, t: r.top, b: r.bottom, l: r.left, r: r.right,
            lines: Math.round(r.height / parseFloat(cs.lineHeight)), words: s.textContent.split(' ').length};
  });
  const boxes = [...nameLines, ...spans];
  for (const s of spans) {
    // is anything on the same line to the left of this form?
    s.led = boxes.some((o) => o !== s && Math.min(o.b, s.b) - Math.max(o.t, s.t) > (s.b - s.t) / 2 && o.r <= s.l + 1);
    s.indent = s.l - hr.left;
  }
  return {text: h.textContent, name: first.nodeType === 3 ? first.textContent : null, spans,
          ld: JSON.parse([...document.querySelectorAll('script[type="application/ld+json"]')].map((x) => x.textContent).find((x) => x.includes('"alternateName"')) || '{}'),
          over: document.documentElement.scrollWidth - innerWidth};
}"""

with Browser() as b:
    r = b.page()
    r.goto(BASE + "/projects/buddhist-bridges/explore/")
    r.wait_for_load_state("networkidle")
    reg = r.evaluate("""() => [...document.querySelectorAll('#reg-table tr.reg-row')].map((x) => (
        {id: x.dataset.person, name: x.dataset.name, hangul: x.cells[1].textContent.trim()}))""")
    check(len(reg) == 43, f"43 records in the register ({len(reg)})")
    p = b.page(width=390, height=844)
    bad = {"text": [], "name": [], "hangul": [], "lang": [], "cut": [], "indent": [], "over": []}
    three = 0
    for rec in reg:
        p.goto(BASE + f"/projects/buddhist-bridges/people/{rec['id']}/")
        p.wait_for_load_state("domcontentloaded")
        for w in (390, 320):
            p.set_viewport_size({"width": w, "height": 844})
            p.evaluate("document.fonts.ready")
            h = p.evaluate(HEAD)
            if w == 390:
                forms = [h["ld"].get("name")] + list(h["ld"].get("alternateName", []))
                three += len(forms) == 3
                if h["text"] != ", ".join(forms) or [s["text"] for s in h["spans"]] != forms[1:]:
                    bad["text"].append((rec["id"], h["text"]))
                if h["name"] != rec["name"]:
                    bad["name"].append(rec["id"])
                if rec["hangul"] and rec["hangul"] not in [s["text"] for s in h["spans"] if s["cls"] == "hangul"]:
                    bad["hangul"].append(rec["id"])
                if any(s["lang"] != "ko" for s in h["spans"]):
                    bad["lang"].append(rec["id"])
            for s in h["spans"]:
                if s["lines"] > 1:
                    bad["cut"].append((rec["id"], w, s["text"]))
                if not s["led"] and abs(s["indent"]) > 1:
                    bad["indent"].append((rec["id"], w, round(s["indent"], 1)))
            if h["over"] > 0:
                bad["over"].append((rec["id"], w, h["over"]))
    check(three >= 20, f"the check is not empty: {three} records have all three forms")
    check(bad["text"] == [], f"each heading is the record's forms, a comma between them in the text: {bad['text'][:4]}")
    check(bad["name"] == [] and bad["hangul"] == [], f"name and Hangul are the register's, character for character: {bad['name'][:4]} {bad['hangul'][:4]}")
    check(bad["lang"] == [], f"every Hangul and hanja form is marked lang=ko: {bad['lang'][:6]}")
    check(bad["cut"] == [], f"at 390 and 320 no Hangul or hanja form is cut across two lines: {bad['cut'][:4]}")
    check(bad["indent"] == [], f"a form that starts a line starts at the heading's left edge: {bad['indent'][:6]}")
    check(bad["over"] == [], f"no heading makes a person page scroll sideways at 390 or 320: {bad['over'][:6]}")
    check(b.errors == [], f"no console errors: {b.errors}")
