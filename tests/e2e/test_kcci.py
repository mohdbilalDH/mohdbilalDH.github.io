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

        check(p.locator("h1").inner_text().strip().startswith("Korean Heritage and Cultural Programming"), f"{w}: h1 is the English title")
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
        check(p.locator(".phead .scale [data-k]").count() >= 5, f"{w}: the scale line is drawn from kcci.json")
        check(p.locator("#method [data-k]").count() >= 8, f"{w}: How it was made is drawn from kcci.json")

        items = p.locator("#findings li.finding")
        check(items.count() == len(D["findings"]) and 3 <= items.count() <= 4, f"{w}: {items.count()} findings")
        for i, f in enumerate(D["findings"]):
            li = items.nth(i)
            check(li.locator(".rmark").count() == 1, f"{w}: {f['id']} has one mark")
            cls = li.locator(".rmark").get_attribute("class")
            check(f"rmark--{f['mark']}" in cls, f"{w}: {f['id']} mark is {f['mark']} ({cls})")
            note = li.locator(".rmark-sup")
            check(note.count() == (1 if f["supplement_flag"] else 0), f"{w}: {f['id']} supplement note iff flagged")
            if f["supplement_flag"]:
                check(f"{f['supplement_alpha']:.2f}" in note.inner_text(), f"{w}: {f['id']} supplement α visible")
            un = li.locator(".unvalidated")
            check(un.count() == (1 if f["unvalidated"] else 0), f"{w}: {f['id']} unvalidated note iff present")

        body = p.locator("main").inner_text()
        check(body.count("Junhyoung Bang") == 1, f"{w}: the human coder is named once")
        check(not re.search(r"\bpending\b|\bTBD\b", body, re.I), f"{w}: no pending or TBD")
        # the page describes only the published dataset v1.1 (author decision 2026-12-08: no v1.2)
        for s in ("1.2", "reproduce.py", "CLAIMS_LEDGER", "AI_USE_LOG"):
            check(s not in body, f"{w}: page text has no {s!r}")
        check("version 1.1" in body and "Version 1.1" in body, f"{w}: dataset and citation say version 1.1")
        check("human coding" not in body.lower(), f"{w}: AI codes never called human coding")
        hrefs = p.eval_on_selector_all("a.btn", "els => els.map(e => e.getAttribute('href'))")
        check(all(h and h != "#" for h in hrefs), f"{w}: no empty button ({hrefs})")
        check(p.locator("a.btn", has_text="Dataset").get_attribute("href") == "https://doi.org/" + D["links"]["dataset_concept_doi"],
              f"{w}: Dataset button resolves to the concept DOI")
        # run.sh builds once without KCCI_TEST_DOI: the article has no DOI yet, so no Article button.
        check(p.locator("a.btn", has_text="Article").count() == 0, f"{w}: no Article button without a DOI")
        check(p.locator("a.btn", has_text="Code").count() == 0, f"{w}: no Code or Codebook button")
        check(p.locator("figure.fig details.fig-table table").count() == 1, f"{w}: the figure has a data table")
        check(p.locator("figure.fig a[href='/data/kcci-heritage/fig1_source.csv']").count() == 1, f"{w}: caption links its source CSV")

        if w == 375:
            sw = p.evaluate("document.documentElement.scrollWidth")
            check(sw <= 375, f"375: no horizontal overflow ({sw})")
            tall = p.evaluate("[...document.querySelectorAll('.rmark')].filter(e => e.getBoundingClientRect().height > 2 * parseFloat(getComputedStyle(e).lineHeight) + 2).length")
            check(tall == 0, f"375: no mark taller than two lines ({tall})")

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
