# The home page and the projects index show the five projects as one card system. Every card has
# the same anatomy: a 2:1 plate drawn at build time from the project's own data (for 長恨 the two
# museum cover photographs, whole), a caption that says what is plotted, the method and the span, the
# title as the card's only link, one line of scope, three headline counts, and the status beside a
# view-project cue. This script asserts that anatomy on both pages, that every plotted value equals
# the data file it is drawn from, and the layout from 1440px down to 320px.
import calendar
import json
import re
from pathlib import Path

from _lib import Browser, BASE, check

DATA = Path(__file__).resolve().parents[2] / "src" / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


# viewport: (columns in the two-card row, columns in the three-card row, form of a one-column card).
# A card in a multi-column row is never narrower than about 340px; under that the row's cards run the
# full width with the plate beside the text ("split"), and on a phone the plate sits above it.
LAYOUT = {
    1440: (2, 3, None),
    1280: (2, 3, None),
    1024: (2, 1, "split"),
    768: (2, 1, "split"),
    641: (1, 1, "split"),
    375: (1, 1, "stacked"),
    320: (1, 1, "stacked"),
}

SNAPSHOT = """() => {
  const R = (e) => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top + scrollY, w: r.width, h: r.height, r: r.right, b: r.bottom + scrollY }; };
  const hit = (c, e) => {
    e.scrollIntoView({ block: 'center', behavior: 'instant' });
    const q = e.getBoundingClientRect();
    const top = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
    return top === c.querySelector('.pcard-title a');
  };
  return {
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    feature: document.querySelectorAll('.pcard--feature').length,
    oldArt: document.querySelectorAll('img[src^="/art/"], .pcard-art').length,
    rows: [...document.querySelectorAll('.card-row')].map((row) => ({
      kind: row.classList.contains('card-row--pair') ? 'pair' : 'trio',
      cards: [...row.querySelectorAll(':scope > .pcard')].map((c) => {
        const plate = c.querySelector('.plate'), pr = plate.getBoundingClientRect();
        const labels = [...plate.querySelectorAll('.pl-t')].map((t) => ({ r: t.getBoundingClientRect(), px: parseFloat(getComputedStyle(t).fontSize), text: t.textContent.trim() }));
        const svg = plate.querySelector('svg.pl');
        return {
          slug: c.dataset.slug,
          box: R(c), fig: R(c.querySelector('.pfig')), plate: R(plate), text: R(c.querySelector('.pcard-text')),
          counts: R(c.querySelector('.pcard-counts')), foot: R(c.querySelector('.pcard-foot')),
          links: c.querySelectorAll('a').length,
          stops: c.querySelectorAll('a, button, input, select, textarea, summary, [tabindex]').length,
          href: c.querySelector('h3.pcard-title a')?.getAttribute('href'),
          kind: c.querySelector('.pcard-kind')?.textContent.trim(),
          dates: c.querySelector('.pcard-dates')?.textContent.trim(),
          state: c.querySelector('.pcard-state')?.textContent.trim(),
          title: c.querySelector('h3.pcard-title')?.textContent.trim(),
          blurb: c.querySelector('.pcard-blurb')?.textContent.trim(),
          nums: [...c.querySelectorAll('.pcard-counts > div')].map((d) => [d.querySelector('dt').textContent.trim(), d.querySelector('dd').textContent.trim()]),
          go: c.querySelector('.pcard-go')?.textContent.trim(),
          goHidden: c.querySelector('.pcard-go')?.getAttribute('aria-hidden'),
          goLink: c.querySelectorAll('.pcard-go a, .pcard-go button, a.btn').length,
          caption: c.querySelector('figure.pfig > figcaption.pcap')?.textContent.replace(/\\s+/g, ' ').trim(),
          svgHidden: svg ? svg.getAttribute('aria-hidden') : null,
          svgNamed: svg ? (svg.hasAttribute('aria-label') || svg.hasAttribute('role') || !!svg.querySelector('title')) : false,
          imgs: [...plate.querySelectorAll('img')].map((i) => ({ alt: i.getAttribute('alt') || '', w: i.getAttribute('width'), h: i.getAttribute('height') })),
          labelPx: labels.map((l) => l.px),
          labelsInside: labels.every((l) => l.r.left >= pr.left - 0.5 && l.r.right <= pr.right + 0.5 && l.r.top >= pr.top - 0.5 && l.r.bottom <= pr.bottom + 0.5),
          labelsApart: labels.every((a, i) => labels.every((b, j) => i >= j || a.r.right <= b.r.left || b.r.right <= a.r.left || a.r.bottom <= b.r.top || b.r.bottom <= a.r.top)),
          labels: labels.map((l) => l.text),
          hits: [plate, c.querySelector('.pcard-counts'), c.querySelector('.pcard-go')].map((e) => hit(c, e)),
        };
      }),
    })),
  };
}"""


def spread(vals):
    return max(vals) - min(vals)


def assert_page(b, route, w):
    """Anatomy and layout of the card rows on one page at one width. Returns the snapshot."""
    pair_cols, trio_cols, single = LAYOUT[w]
    p = b.page(w, 900)
    art = []
    p.on("request", lambda r: art.append(r.url) if "/art/" in r.url else None)
    p.goto(BASE + route)
    p.wait_for_load_state("networkidle")
    s = p.evaluate(SNAPSHOT)
    tag = f"{route} {w}"
    cards = [c for row in s["rows"] for c in row["cards"]]

    check(len(cards) == 5 and p.locator(".pcard").count() == 5, f"{tag}: five project entries")
    check([(r["kind"], len(r["cards"])) for r in s["rows"]] == [("pair", 2), ("trio", 3)],
          f"{tag}: one row of two and one row of three, no card alone")
    check(s["feature"] == 0, f"{tag}: no feature variant: every card is the same card")
    check(s["oldArt"] == 0 and art == [], f"{tag}: no card image from /art/ ({art[:2]})")
    check(s["overflow"] <= 0, f"{tag}: no horizontal overflow ({s['overflow']}px)")

    for c in cards:
        n = f"{tag} {c['slug']}"
        ok = (c["kind"] and c["dates"] and c["state"] and len(c["blurb"] or "") > 80 and len(c["nums"]) == 3
              and all(a and d for a, d in c["nums"]))
        check(ok, f"{n}: method, span, status, a scope line and three headline counts")
        check(c["links"] == 1 and c["stops"] == 1 and c["href"], f"{n}: the title is the card's one link and one tab stop")
        check(all(c["hits"]), f"{n}: the link covers the plate, the counts and the cue ({c['hits']})")
        check(c["go"] == "View project" and c["goHidden"] == "true" and c["goLink"] == 0,
              f"{n}: view-project cue, not a second link")
        check(abs(c["plate"]["w"] / c["plate"]["h"] - 2) < 0.02,
              f"{n}: plate is 2:1 ({c['plate']['w']:.0f}x{c['plate']['h']:.0f})")
        # The caption is the plate's text equivalent and the figure's accessible name. It says what the
        # plate shows, not what the project is called.
        cap = c["caption"] or ""
        check(len(cap) > 60 and c["title"][:12] not in cap, f"{n}: caption describes the plate, not the project ({cap!r})")
        if c["imgs"]:
            check(all(len(i["alt"]) > 60 and c["title"][:12] not in i["alt"] and i["w"] and i["h"] for i in c["imgs"]),
                  f"{n}: each photograph has its own alt and dimensions")
        else:
            check(c["svgHidden"] == "true" and not c["svgNamed"],
                  f"{n}: the drawing is hidden from assistive technology; the caption is its one equivalent")
            check(len(c["labels"]) >= 2 and min(c["labelPx"]) >= 11, f"{n}: plate labels at 11px or more ({c['labelPx']})")
            check(c["labelsInside"] and c["labelsApart"], f"{n}: plate labels inside the plate and clear of each other")

    for row, cols in zip(s["rows"], (pair_cols, trio_cols)):
        rc = row["cards"]
        n = f"{tag} {row['kind']}"
        xs = sorted({round(c["box"]["x"]) for c in rc})
        check(len(xs) == cols, f"{n}: {cols} column(s) ({xs})")
        if cols > 1:
            check(spread([c["box"]["h"] for c in rc]) <= 1, f"{n}: equal heights ({[round(c['box']['h']) for c in rc]})")
            check(spread([c["counts"]["y"] for c in rc]) <= 1 and spread([c["foot"]["y"] for c in rc]) <= 1,
                  f"{n}: counts and status on one line across the row")
            check(min(c["box"]["w"] for c in rc) >= 340, f"{n}: no column under 340px ({[round(c['box']['w']) for c in rc]})")
        for c in rc:
            if cols > 1 or single == "stacked":
                check(c["text"]["y"] >= c["fig"]["b"] - 1 and c["fig"]["w"] >= c["box"]["w"] - 3,
                      f"{n} {c['slug']}: plate above the text, the full width of the card")
            else:
                check(c["text"]["x"] >= c["fig"]["r"] - 1 and abs(c["text"]["y"] - c["fig"]["y"]) <= 2,
                      f"{n} {c['slug']}: plate beside the text")
                check(c["counts"]["w"] >= c["box"]["w"] - 3 and c["counts"]["y"] >= max(c["fig"]["b"], c["text"]["b"]) - 1,
                      f"{n} {c['slug']}: counts run the full width beneath plate and text")
            check(abs(c["foot"]["b"] - c["box"]["b"]) <= 2, f"{n} {c['slug']}: status row closes the card, no dead zone")
    return p, s, cards


def stacked(cols, base, k, key, tol=0.03):
    """True when each column's segments are stacked from the baseline with heights k * value."""
    for c in cols:
        acc = 0
        for seg in c["segs"]:
            acc += seg["v"]
            if abs((base - seg["top"]) - k * acc) > tol:
                return False, f"{c['year']} {seg[key]}"
    return True, ""


with Browser() as b:
    text = {}
    for route in ["/projects/", "/"]:
        for w in LAYOUT:
            p, s, cards = assert_page(b, route, w)
            text[(route, w)] = [(c["slug"], c["kind"], c["dates"], c["title"], c["blurb"], c["nums"], c["state"], c["caption"], c["labels"]) for c in cards]
            if route == "/projects/":
                check(p.locator(".section-heading").first.text_content().strip() == "Digital editions and datasets",
                      f"{w}: first section heading")
            if w != 1440:
                p.context.close()
                continue

            # ---- the plates against the data files (1440, both pages) ----
            tag = f"{route} plate"
            by = {c["slug"]: c for c in cards}

            # Buddhist Bridges: one mark per carried mediator, placed on a linear axis by its years.
            core, story, people = load("core.json"), load("story.json"), load("people.json")["people"]
            bands, sizes = core["bands"], story["cohort_sizes"]
            bb = p.evaluate("""() => { const s = document.querySelector('svg.pl[data-plate="buddhist-bridges"]'); const n = (e, a) => e[a].baseVal.value; return {
              n: +s.dataset.n,
              lives: [...s.querySelectorAll('rect.life')].map((e) => ({ id: e.dataset.id, band: e.dataset.band, s: +e.dataset.s, e: +e.dataset.e, doc: e.dataset.doc, x: n(e, 'x'), w: n(e, 'width'), fill: e.getAttribute('fill') })),
              cohorts: [...s.querySelectorAll('rect.cohort')].map((e) => ({ band: e.dataset.band, n: +e.dataset.n, x: n(e, 'x'), w: n(e, 'width') })),
              voids: [...s.querySelectorAll('line.cohort--void')].map((e) => e.dataset.band) }; }""")
            num = lambda v: int(v) if v not in (None, "") else None
            want = {}
            for person in people:
                bi, de = num(person.get("birth")), num(person.get("death"))
                fl = person.get("floruit") or [None, None]
                doc = bi is not None and de is not None
                st = bi if doc else (num(fl[0]) if num(fl[0]) is not None else bi)
                en = de if doc else (num(fl[1]) if num(fl[1]) is not None else st)
                want[person["id"]] = (person["band"], st, en, "1" if doc else "0")
            got = {l["id"]: (l["band"], l["s"], l["e"], l["doc"]) for l in bb["lives"]}
            check(bb["n"] == len(people) == core["counts"]["people_carried"] == len(bb["lives"]),
                  f"{tag}: Buddhist Bridges draws every carried mediator ({len(bb['lives'])})")
            check(got == want, f"{tag}: each mediator's cohort, years and kind of dating equal people.json")
            check(all((l["fill"] == "var(--navy)") == (l["doc"] == "1") for l in bb["lives"]),
                  f"{tag}: solid marks are documented lifespans, hollow marks are not")
            t0, t1 = bands[0]["start"], bands[-1]["end"]
            first = next(c for c in bb["cohorts"] if c["band"] == bands[0]["id"])
            last = next(c for c in bb["cohorts"] if c["band"] == bands[-1]["id"])
            ax0, ax1 = first["x"] - 0.4, last["x"] + last["w"] + 0.4
            ax = lambda yr: ax0 + (yr - t0) / (t1 - t0) * (ax1 - ax0)
            off = [l["id"] for l in bb["lives"]
                   if abs((l["x"] + l["w"] / 2) - (ax(l["s"]) + ax(l["e"])) / 2) > 0.1
                   or (ax(l["e"]) - ax(l["s"]) >= 6 and abs(l["w"] - (ax(l["e"]) - ax(l["s"]))) > 1.3)]
            check(off == [], f"{tag}: every mark sits at its own years on the time axis ({off[:4]})")
            check({c["band"]: c["n"] for c in bb["cohorts"]} == {k: v for k, v in sizes.items() if v}
                  and all(sum(1 for l in bb["lives"] if l["band"] == c["band"]) == c["n"] for c in bb["cohorts"]),
                  f"{tag}: cohort strip equals story.json cohort sizes")
            empty = [bd for bd in bands if sizes[bd["id"]] == 0]
            check(bb["voids"] == [bd["id"] for bd in empty] and not any(l["band"] in bb["voids"] for l in bb["lives"]),
                  f"{tag}: the cohort with no carried record is drawn empty ({bb['voids']})")
            cap = by["buddhist-bridges"]["caption"]
            check(f"{len(people)} mediators" in cap and by["buddhist-bridges"]["dates"] in cap
                  and all(f"{bd['start']}–{bd['end']}" in cap for bd in empty),
                  f"{tag}: Buddhist Bridges caption states the count, the span and the empty stretch ({cap!r})")
            check(by["buddhist-bridges"]["labels"] == [str(t0)] + [str(y) for bd in empty for y in (bd["start"], bd["end"])],
                  f"{tag}: Buddhist Bridges axis labels ({by['buddhist-bridges']['labels']})")

            COLS = """(sel) => { const s = document.querySelector(sel); const n = (e, a) => e[a].baseVal.value; return {
              base: n(s.querySelector(':scope > line'), 'y1'),
              cols: [...s.querySelectorAll('g.col')].map((g) => ({ year: +g.dataset.year, total: +g.dataset.total, d: { ...g.dataset },
                segs: [...g.querySelectorAll('rect')].map((r) => ({ cls: r.getAttribute('class'), paper: r.dataset.paper, grade: r.dataset.grade, mark: r.dataset.mark,
                  v: +r.dataset.v, top: n(r, 'y'), h: n(r, 'height'), dash: r.getAttribute('stroke-dasharray'), fill: r.getAttribute('fill') })) })) }; }"""

            # Hallyu in the Indian press: the print series, stacked by newspaper.
            S = load("hallyu.json")["print_series"]
            rows, papers = S["rows"], S["papers"]
            pr = p.evaluate(COLS, 'svg.pl[data-plate="hallyu-indian-press"]')
            check([(c["year"], c["total"], {x["paper"]: x["v"] for x in c["segs"]}) for c in pr["cols"]]
                  == [(r["year"], r["total"], {q: r[q] for q in papers if r[q] > 0}) for r in rows]
                  and sum(c["total"] for c in pr["cols"]) == S["total"],
                  f"{tag}: press columns equal hallyu.json, year by year and paper by paper ({S['total']} articles)")
            top = max(pr["cols"], key=lambda c: c["total"])
            k = (pr["base"] - min(x["top"] for x in top["segs"])) / top["total"]
            ok, where = stacked(pr["cols"], pr["base"], k, "paper")
            check(ok, f"{tag}: press column heights are proportional to the counts ({where})")
            marks = {(c["year"], x["paper"]): x["mark"] for c in pr["cols"] for x in c["segs"]}
            an = S["anomaly"]
            check(all(m == ("partial" if y == S["partial_year"] else "suspect" if (y, q) == (an["year"], an["paper"]) else "solid")
                      for (y, q), m in marks.items()) and (an["year"], an["paper"]) in marks,
                  f"{tag}: the suspected gap ({an['year']}) and the partial year ({S['partial_year']}) are marked as such")
            peak = max(r["total"] for r in rows if r["year"] != S["partial_year"])
            check(by["hallyu-indian-press"]["labels"] == [str(rows[0]["year"]), str(an["year"]), str(rows[-1]["year"]), str(peak)],
                  f"{tag}: press labels are the first, the gap and the last year and the peak count ({by['hallyu-indian-press']['labels']})")
            cap = by["hallyu-indian-press"]["caption"]
            check(f"{rows[0]['year']}–{rows[-1]['year']}" in cap and all(S["paper_names"][q] in cap for q in papers)
                  and str(an["year"]) in cap and str(S["partial_year"]) in cap, f"{tag}: press caption names unit, period and key ({cap!r})")

            # Hallyu events in India: occurrences per year, stacked by evidence grade.
            ev = load("hallyu-events.json")
            er = p.evaluate(COLS, 'svg.pl[data-plate="hallyu-india-events"]')
            check([(c["year"], c["total"], [(x["grade"], x["v"]) for x in c["segs"]]) for c in er["cols"]]
                  == [(r["year"], r["all"], [(g, r[g]) for g in "ABC" if r[g]]) for r in ev["by_year"]],
                  f"{tag}: event columns equal hallyu-events.json, year by year and grade by grade")
            check({g: sum(x["v"] for c in er["cols"] for x in c["segs"] if x["grade"] == g) for g in "ABC"} == ev["scale"]["grades"]
                  and sum(c["total"] for c in er["cols"]) == ev["scale"]["occurrences"],
                  f"{tag}: event plate sums to the register ({ev['scale']['occurrences']} occurrences)")
            for c in er["cols"]:
                for x in c["segs"]:
                    if x["grade"] == "C":
                        x["top"] -= 0.6  # the hollow mark is drawn inside its own outline
            top = max(er["cols"], key=lambda c: c["total"])
            k = (er["base"] - min(x["top"] for x in top["segs"])) / top["total"]
            ok, where = stacked(er["cols"], er["base"], k, "grade")
            check(ok, f"{tag}: event column heights are proportional to the counts ({where})")
            check(all((x["fill"] == "var(--ground)") == (x["grade"] == "C") for c in er["cols"] for x in c["segs"]),
                  f"{tag}: grade C is hollow, A and B are solid: never colour alone")
            ys = ev["by_year"]
            check(by["hallyu-india-events"]["labels"] == [str(ys[0]["year"]), str(ys[-1]["year"]), str(max(r["all"] for r in ys))],
                  f"{tag}: event labels are the first and last year and the peak count ({by['hallyu-india-events']['labels']})")
            cap = by["hallyu-india-events"]["caption"]
            check(f"{ys[0]['year']}–{ys[-1]['year']}" in cap and "evidence grade" in cap, f"{tag}: event caption names unit, period and key ({cap!r})")

            # Heritage at KCC India: editions per year, the heritage subset from the baseline.
            K = load("kcci.json")
            ky, part = K["timeline"]["years"], K["timeline"]["partial_year"]
            kr = p.evaluate(COLS, 'svg.pl[data-plate="kcci-heritage"]')
            check([(c["year"], int(c["d"]["editions"]), int(c["d"]["heritage"]), int(c["d"]["unknown"]), c["d"]["partial"]) for c in kr["cols"]]
                  == [(y["year"], y["editions"], y["heritage"], y["unknown"], "1" if y["year"] == part else "0") for y in ky]
                  and sum(y["editions"] for y in ky) == K["counts"]["editions"],
                  f"{tag}: KCCI columns equal kcci.json, year by year ({K['counts']['editions']} editions)")
            top = max(kr["cols"], key=lambda c: int(c["d"]["editions"]))
            k = next(x["h"] for x in top["segs"] if x["cls"] == "ed") / int(top["d"]["editions"])
            bad = []
            for c in kr["cols"]:
                seg = {x["cls"]: x for x in c["segs"]}
                e, h, u = int(c["d"]["editions"]), int(c["d"]["heritage"]), int(c["d"]["unknown"])
                if abs(seg["ed"]["h"] - k * e) > 0.03 or abs(seg["ed"]["top"] + seg["ed"]["h"] - kr["base"]) > 0.03:
                    bad.append((c["year"], "editions"))
                if ("her" in seg) != (h > 0) or (h and (abs(seg["her"]["h"] - k * h) > 0.03 or abs(seg["her"]["top"] + seg["her"]["h"] - kr["base"]) > 0.03)):
                    bad.append((c["year"], "heritage"))
                if ("unk" in seg) != (u > 0) or (u and (abs(seg["unk"]["h"] - k * u) > 0.03 or abs(seg["unk"]["top"] - seg["ed"]["top"]) > 0.03)):
                    bad.append((c["year"], "unknown"))
                if bool(seg["ed"]["dash"]) != (c["year"] == part):
                    bad.append((c["year"], "partial"))
            check(bad == [], f"{tag}: KCCI heights are proportional; heritage rises from the baseline inside its column; the partial year is dashed ({bad[:4]})")
            check(by["kcci-heritage"]["labels"] == [str(ky[0]["year"]), str(ky[-1]["year"]), str(max(y["editions"] for y in ky))],
                  f"{tag}: KCCI labels are the first and last year and the peak count ({by['kcci-heritage']['labels']})")
            cap = by["kcci-heritage"]["caption"]
            check(f"{ky[0]['year']}–{ky[-1]['year']}" in cap and "heritage" in cap and str(part) in cap, f"{tag}: KCCI caption names unit, period and key ({cap!r})")

            # 長恨: the two museum photographs, whole and untouched, dated from the colophons.
            HAN = {ch: i + 1 for i, ch in enumerate("一二三四五六七八九")}

            def han(x):
                if "十" not in x:
                    return HAN[x]
                t, u = x.split("十")
                return (HAN[t] if t else 1) * 10 + (HAN[u] if u else 0)

            def issued(issue):
                for it in load("jh/items.json").get(issue, []):
                    for blk in it.get("blocks") or []:
                        for line in blk["lines"] if blk.get("kind") == "colophon" else []:
                            m = re.match(r"^昭和(.+?)年(.+?)月(.+?)日\s*發行$", line)
                            if m:
                                y, mo, d = (han(g) for g in m.groups())
                                return f"{d} {calendar.month_name[mo]} {1925 + y}"

            covers = p.locator('.plate [data-plate="janghan"] img')
            covers.first.scroll_into_view_if_needed()
            p.wait_for_function("[...document.querySelectorAll('.plate [data-plate=\"janghan\"] img')].every((i) => i.complete && i.naturalWidth > 0)")
            jh = p.evaluate("""() => { const box = document.querySelector('.plate [data-plate="janghan"]'); const pl = box.closest('.plate').getBoundingClientRect();
              const a = document.querySelector('.pcard[data-slug="janghan"] .pcard-title a');
              return { d1: box.getAttribute('data-issued-1'), d2: box.getAttribute('data-issued-2'), veil: getComputedStyle(a, '::after').backgroundColor,
                imgs: [...box.querySelectorAll('img')].map((i) => { const r = i.getBoundingClientRect(), cs = getComputedStyle(i);
                  let clean = true; for (let e = i; e && !e.classList.contains('pcard'); e = e.parentElement) { const s = getComputedStyle(e); clean = clean && s.filter === 'none' && s.opacity === '1' && s.mixBlendMode === 'normal'; }
                  return { src: i.getAttribute('src'), shown: r.width / r.height, natural: i.naturalWidth / i.naturalHeight, fit: cs.objectFit, clean,
                    inside: r.left >= pl.left && r.right <= pl.right && r.top >= pl.top && r.bottom <= pl.bottom }; }) }; }""")
            check([i["src"] for i in jh["imgs"]] == ["/janghan/assets/jh01-cover-emuseum.jpg", "/janghan/assets/jh02-cover-emuseum.jpg"],
                  f"{tag}: 長恨 plate is the two e-Museum cover photographs")
            check(all(abs(i["shown"] - i["natural"]) < 0.01 and i["fit"] in ("fill", "contain") and i["inside"] for i in jh["imgs"]),
                  f"{tag}: both covers are shown whole: not cropped, not stretched, inside the plate ({jh['imgs']})")
            check(all(i["clean"] for i in jh["imgs"]) and jh["veil"] == "rgba(0, 0, 0, 0)",
                  f"{tag}: nothing recolours or overlays the photographs")
            cap = by["janghan"]["caption"]
            check((jh["d1"], jh["d2"]) == (issued("jh01"), issued("jh02")) and jh["d1"] in cap and jh["d2"] in cap,
                  f"{tag}: issue dates are read from the two colophons ({jh['d1']}; {jh['d2']})")
            check("National Museum of Korean Contemporary History" in cap and "KOGL Type 4" in cap, f"{tag}: caption credits the museum and the licence")
            check(by["janghan"]["labels"] == [], f"{tag}: no label is set over the photographs")
            check(p.locator('.pcard[data-slug="janghan"] .pcard-title a [lang="ko"]').all_inner_texts() == ["長恨"],
                  f"{tag}: the hanja in the title is marked as Korean")

            # the headline counts on the cards are the data files' own
            jhi = load("jh/items.json")
            sc, kc = ev["scale"], K["counts"]
            want = {
                "janghan": [str(sum(1 for i in jhi["jh01"] if i["kind"] == "item")), str(len(load("jh/people.json"))), str(len(load("jh/gazetteer.json")))],
                "buddhist-bridges": [str(core["counts"]["people_carried"]), str(core["counts"]["sources"]), str(len(bands))],
                "hallyu-india-events": [f"{sc['occurrences']:,}", f"{sc['cities']:,}", f"{sc['sources']:,}"],
                "kcci-heritage": [f"{kc['versions']:,}", f"{kc['posts']:,}", f"{kc['editions']:,}"],
            }
            check(all([a for a, _ in by[k]["nums"]] == v for k, v in want.items()) and by["hallyu-indian-press"]["nums"][0][0] == f"{S['total']:,}",
                  f"{tag}: headline counts equal the data files")

            # the figure is named by its caption in the accessibility tree
            cap = by["hallyu-india-events"]["caption"]
            snap = p.locator('.pcard[data-slug="hallyu-india-events"] figure.pfig').aria_snapshot()
            check(f'figure "{cap[:40]}' in snap.splitlines()[0], f"{tag}: the plate is a figure named by its caption ({snap[:80]!r})")

            if route == "/projects/":
                # hover and keyboard focus change the border and the title colour, nothing else
                navy = p.evaluate("(() => { const e = document.createElement('i'); e.style.color = 'var(--navy)'; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c; })()")
                card = p.locator('.pcard[data-slug="buddhist-bridges"]')
                card.hover()
                p.wait_for_timeout(500)
                hov = card.evaluate("c => { const s = getComputedStyle(c); return [s.borderTopColor, getComputedStyle(c.querySelector('.pcard-title a')).color, s.boxShadow, s.transform]; }")
                check(hov == [navy, navy, "none", "none"], f"hover: navy border and title, no shadow, no movement ({hov})")
                p.mouse.move(2, 2)
                p.evaluate("document.activeElement && document.activeElement.blur()")
                order = []
                for _ in range(80):
                    p.keyboard.press("Tab")
                    slug = p.evaluate("document.activeElement?.closest('.pcard')?.dataset.slug || null")
                    if slug:
                        order.append(slug)
                        if len(order) == 1:
                            ring = p.evaluate("(() => { const s = getComputedStyle(document.activeElement.closest('.pcard')); return [s.outlineStyle, s.outlineWidth, s.outlineColor]; })()")
                    elif order:
                        break
                check(order == [c["slug"] for c in cards], f"keyboard: one tab stop per card, in reading order ({order})")
                check(ring == ["solid", "2px", navy], f"keyboard: the focused card carries a 2px navy ring ({ring})")
            p.context.close()

    # one system: the home page and the projects page print the same five cards, at every width
    for w in LAYOUT:
        check(text[("/", w)] == text[("/projects/", w)], f"{w}: home and projects show the same cards, captions and labels")

    check(b.errors == [], f"no console errors: {b.errors}")
    check(b.bad_requests() == [], f"no failed resource loads: {b.bad_requests()[:5]}")
