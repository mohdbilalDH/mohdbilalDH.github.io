# The KCCI heritage page reads every number from src/data/kcci.json, marks each finding with the
# reliability of the codes it rests on, and renders no button whose target does not exist yet.
import json
import re
from datetime import date
from _lib import Browser, BASE, check

D = json.load(open("src/data/kcci.json", encoding="utf-8"))
KO = "주인도한국문화원의 한국 유산과 문화 프로그램 운영에 관한 내용분석(2012~2026)"
URL = BASE + "/projects/kcci-heritage/"


def value(key):
    """Resolve a data-k path in kcci.json; three keys are computed (hypotheses, blind-checked total)."""
    if key == "hypotheses.length":
        return len(D["hypotheses"])
    if key == "alpha.blind_checked":  # random sample + supplement
        return D["alpha"]["V3A"]["heritage_element"]["n"] + D["alpha"]["V3B"]["heritage_element"]["n"]
    if key == "hypotheses.refuted":
        return sum(h["verdict"].startswith("REFUTED") for h in D["hypotheses"])
    if key == "hypotheses.supported":
        return sum(h["verdict"].startswith("SUPPORTED") for h in D["hypotheses"])
    x = D
    for part in key.split("."):
        x = x[int(part)] if isinstance(x, list) else x[part]
    return x


def shown(text, v):
    if isinstance(v, str):  # an ISO date, printed as "14 October 2026"
        d = date.fromisoformat(v)
        return text == f"{d.day} {d.strftime('%B %Y')}"
    return float(text.replace(",", "")) == float(v)


with Browser() as b:
    for w in (1280, 375):
        p = b.page(w, 900)
        p.goto(URL)
        p.wait_for_load_state("networkidle")
        # the full record is a set of closed disclosures; open them so their text can be read
        p.evaluate("document.querySelectorAll('details.rec').forEach(d => d.open = true)")

        check(p.locator("h1").inner_text().strip() == "Heritage and Hallyu at the Korean Cultural Centre India, 2012–2026", f"{w}: h1 is the short display title")
        check(p.locator(".full-title").inner_text().strip().startswith("Korean Heritage and Cultural Programming: A Content Analysis"), f"{w}: full article title under the h1")
        ko = p.locator(f"[lang='ko']:text-is('{KO}')")
        check(ko.count() == 1, f"{w}: Korean title once, with lang=ko")

        nums = p.locator("[data-k]")
        check(nums.count() >= 10, f"{w}: numbers carry their kcci.json key ({nums.count()})")
        keys = set()
        for i in range(nums.count()):
            el = nums.nth(i)
            k, t = el.get_attribute("data-k"), el.inner_text().strip()
            keys.add(k)
            check(shown(t, value(k)), f"{w}: {k} shows {t!r} = kcci.json {value(k)!r}")
        for k in ("counts.versions", "counts.posts", "counts.editions", "counts.collected",
                  "counts.archived_missing", "counts.archived_recovered", "alpha.V3A.heritage_element.a"):
            check(k in keys, f"{w}: {k} is on the page")
        check(p.locator(".scale-cell").count() == 0, f"{w}: no metric boxes")
        check(p.locator("#method [data-k]").count() >= 8, f"{w}: How it was made is drawn from kcci.json")

        items = p.locator("#findings li.finding")
        check(items.count() == len(D["findings"]), f"{w}: {items.count()} findings")
        for f in D["findings"]:
            for c in f["claims"]:
                li = p.locator(f"#claim-{c['id']}")
                check(li.locator(".rmark").count() == 1, f"{w}: {c['id']} has one mark")
                cls = li.locator(".rmark").get_attribute("class")
                check(f"rmark--{c['mark']}" in cls, f"{w}: {c['id']} mark is {c['mark']} ({cls})")
                mark = li.locator(".rmark").inner_text()
                if c["mark"] == "unchecked":
                    check("α" not in mark and "not in the human check" in mark, f"{w}: {c['id']} unchecked claim shows no α")
                else:
                    check(f"α {c['alpha']:.2f}" in mark, f"{w}: {c['id']} shows α {c['alpha']:.2f}")
                note = li.locator(".rmark-sup")
                check(note.count() == (1 if c["supplement_flag"] else 0), f"{w}: {c['id']} supplement note iff flagged")
                if c["supplement_flag"]:
                    check(f"{c['supplement_alpha']:.2f}" in note.inner_text(), f"{w}: {c['id']} supplement α visible")
                ev = li.locator(".ev").inner_text()
                for e in c["evidence"]:
                    for k in ("n", "d", "pct"):
                        if k in e:
                            check(e[k] in ev, f"{w}: {c['id']} shows {k}={e[k]} ({e['label']})")
                if w == 1280:
                    li.locator("details.claim-more summary").click()
                    more = li.locator("details.claim-more").inner_text()
                    check(c["denominator"] in more, f"{c['id']}: denominator shown")
                    if c.get("unvalidated"):
                        check(c["unvalidated"] in more, f"{c['id']}: unchecked reason shown")
                    if c.get("sensitivity"):
                        check(c["sensitivity"] in more, f"{c['id']}: robustness note shown")

        rows = p.locator("#propositions tbody tr")
        check(rows.count() == 5, f"{w}: five propositions in the table")
        for i, h in enumerate(D["propositions"]):
            check(h["verdict"] in rows.nth(i).inner_text(), f"{w}: {h['id']} verdict is the article's")

        # summary: the authors' abstract and 국문요약 behind one switch, each with its language
        check(p.locator(".sumpanel[lang='ko']").count() == 1 and p.locator(".sumpanel[lang='en']").count() == 1, f"{w}: both summaries, with lang")
        check(p.locator(".sumpanel[lang='ko']").is_hidden() and p.locator(".sumpanel[lang='en']").is_visible(), f"{w}: English summary shown first")
        p.locator(".langswitch button[data-lang='ko']").click()
        check(p.locator(".sumpanel[lang='ko']").is_visible() and p.locator(".sumpanel[lang='en']").is_hidden(), f"{w}: switch shows the 국문요약")
        check(p.locator(".langswitch button[data-lang='ko']").get_attribute("aria-pressed") == "true", f"{w}: switch state is announced")
        p.locator(".langswitch button[data-lang='en']").click()
        check(D["summary"]["ko"] in p.locator(".sumpanel[lang='ko']").inner_text(), f"{w}: 국문요약 is the article's, verbatim")

        for r in D["references"]:
            check(r["text"][:40] in p.locator("#references").inner_text(), f"{w}: reference {r['key']} listed")

        body = p.locator("main").inner_text()
        check(body.count("Junhyoung Bang") == 1, f"{w}: the human coder is named once")
        check(not re.search(r"\bpending\b|\bTBD\b", body, re.I), f"{w}: no pending or TBD")
        # the page describes only the published dataset v1.1 (author decision 2026-12-08: no v1.2)
        # a standalone 1.2 (a version number), not digits inside a DOI such as 09700161.2017
        check(not re.search(r"(?<![\d.])1\.2(?!\d)", body), f"{w}: page text has no version '1.2'")
        for s in ("reproduce.py", "CLAIMS_LEDGER", "AI_USE_LOG"):
            check(s not in body, f"{w}: page text has no {s!r}")
        check("version 1.1" in body and "Version 1.1" in body, f"{w}: dataset and citation say version 1.1")
        check("human coding" not in body.lower(), f"{w}: AI codes never called human coding")
        check("Publication details will be added when the article is published." in body, f"{w}: article publication pending, in the agreed words")
        check(p.locator("a.btn", has_text="Article").count() == 0, f"{w}: no Article button without a DOI")
        check(p.locator(f"a[href='https://doi.org/{D['links']['dataset_concept_doi']}']").count() >= 2, f"{w}: dataset DOI linked (status line and citation)")

        # the record's figures (cards) and the essay's stepped charts
        figs = p.locator("figure.fig")
        check(figs.count() == 5, f"{w}: five figures in the record ({figs.count()})")
        for i in range(figs.count()):
            fig = figs.nth(i)
            check(fig.locator("details.fig-table table").count() == 1, f"{w}: figure {i + 1} has a data table")
            check(fig.locator("figcaption a[href^='/data/kcci-heritage/'][download]").count() == 1, f"{w}: figure {i + 1} links its source CSV")
            check(fig.locator("svg[role='img'][aria-label]").count() == 1, f"{w}: figure {i + 1} has a text description")
        essay = p.locator("figure.ek, figure.ew, figure.el")
        check(essay.count() == 4, f"{w}: four essay charts ({essay.count()})")
        for i in range(essay.count()):
            fig = essay.nth(i)
            check(fig.locator("details.fig-table table").count() == 1, f"{w}: essay chart {i + 1} has a data table")
            check(fig.locator("[role='img'][aria-label]").count() == 1, f"{w}: essay chart {i + 1} has a text description")
        for sel, n in (("#years", 3), ("#hallyu", 3), ("#languages", 2)):
            btns = p.locator(f"{sel} .stepper button")
            check(btns.count() == n and p.locator(f"{sel} .stepper").is_visible(), f"{w}: {sel} has {n} step buttons")
            for k in range(n, 0, -1):
                btns.nth(k - 1).click()
                st = p.locator(f"{sel} .scrolly [data-state]").get_attribute("data-state")
                check(st == str(k) and btns.nth(k - 1).get_attribute("aria-pressed") == "true", f"{w}: {sel} button {k} sets state {st}")
        # photographs: alt text, a credit with licence and source, never shown larger than the file
        imgs = p.locator("main img")
        check(imgs.count() == 5, f"{w}: five photographs ({imgs.count()})")
        for i in range(imgs.count()):
            im = imgs.nth(i)
            im.scroll_into_view_if_needed()
            check(len(im.get_attribute("alt") or "") > 30, f"{w}: photo {i + 1} has alt text")
            fc = im.locator("xpath=following-sibling::figcaption")
            check(fc.locator("a[href='https://creativecommons.org/licenses/by-sa/2.0/']").count() == 1
                  and fc.locator("a[href^='https://commons.wikimedia.org/wiki/File:']").count() == 1, f"{w}: photo {i + 1} credited with licence and source")
            nat, shown_w = im.evaluate("e => [e.naturalWidth, e.getBoundingClientRect().width]")
            check(nat > 0 and shown_w <= nat + 1, f"{w}: photo {i + 1} not upscaled ({shown_w:.0f} of {nat})")

        if w == 375:
            sw = p.evaluate("document.documentElement.scrollWidth")
            check(sw <= 375, f"375: no horizontal overflow ({sw})")
            tall = p.evaluate("[...document.querySelectorAll('.rmark')].filter(e => e.getBoundingClientRect().height > 2 * parseFloat(getComputedStyle(e).lineHeight) + 2).length")
            check(tall == 0, f"375: no mark taller than two lines ({tall})")

    # reduced motion: the charts change state without transitions
    rm = b.page(1280, 900)
    rm.emulate_media(reduced_motion="reduce")
    rm.goto(URL)
    dur = rm.evaluate("getComputedStyle(document.querySelector('#fig-years .her')).transitionDuration")
    check(all(float(x.rstrip('s')) == 0 for x in dur.split(',')), f"reduced motion: no chart transitions ({dur})")
    # a link to a part of the record opens it
    rm.goto(URL + "#propositions")
    check(rm.evaluate("document.getElementById('propositions').open") is True, "a #propositions link opens that part")

    heads = b.page()
    heads.goto(URL)
    # no article DOI in this build: no Scholar citation_* tags, so no phantom record (final review, Minor 4)
    tags = heads.eval_on_selector_all("meta[name^='citation_']", "els => els.map(e => e.name)")
    check(tags == [], f"no citation_* tags without an article DOI ({tags})")
    ld = [json.loads(s) for s in heads.eval_on_selector_all("script[type='application/ld+json']", "els => els.map(e => e.textContent)")]
    art = [x for x in ld if x.get("@type") == "ScholarlyArticle"]
    check(len(art) == 1 and len(art[0]["author"]) == 2 and art[0]["isBasedOn"]["@type"] == "Dataset", "ScholarlyArticle JSON-LD with the dataset")
    check(b.errors == [], f"no console errors: {b.errors}")
    check(b.bad_requests() == [], f"no failed resource loads: {b.bad_requests()[:5]}")

# projects.ts card counts equal kcci.json
src = open("src/data/projects.ts", encoding="utf-8").read()
entry = src[src.index("slug: 'kcci-heritage'"):]
entry = entry[:entry.index("summaryKo")]
cards = [int(n.replace(",", "")) for n in re.findall(r"\{ n: '([\d,]+)'", entry)]
check(cards == [D["counts"]["versions"], D["counts"]["posts"], D["counts"]["editions"]], f"card counts equal kcci.json ({cards})")
