# kcci.json is derived from the deposit, not typed: counts, the hero figure, the α tables, the
# reliability marks and the links. Plain Python (no browser); listed by tests/run.sh like the others.
import csv, json, os, subprocess, tempfile
from _lib import check

DEP = os.environ.get("KCCI_DEP", "../../KCCI_Heritage_Paper/07_zenodo/v1.1/kcci_programme_corpus_2012-2026")  # published v1.1
d = json.load(open("src/data/kcci.json", encoding="utf-8"))

c = d["counts"]
want = dict(versions=4012, versions_en=2197, versions_ko=1815, posts=2472, editions=589,
            archived_missing=138, archived_recovered=71)
for k, v in want.items():
    check(c.get(k) == v, f"counts.{k} == {v} (got {c.get(k)})")
check(c.get("collected") == "2026-10-14", "collection date read from the deposit")

with open(f"{DEP}/results/figures/source_data/fig1_source.csv", encoding="utf-8") as f:
    rows = [{k: (r[k] if k == "domain" else float(r[k])) for k in ("domain", "2012–19", "2020–21", "2022–26")}
            for r in csv.DictReader(f)]
check(d["figure_n"] == {g: dict(zip(("2012–19", "2020–21", "2022–26"), ns)) for g, ns in
    (("heritage", (255, 93, 176)), ("Hallyu", (254, 94, 179)), ("others", (267, 95, 181)))}, "figure denominators carried from n_note")
check(d["figure"] == rows, f"figure rows equal fig1_source.csv ({len(rows)} rows)")

a = d["alpha"]
check(a["V3A"]["heritage_element"]["a"] == 0.63, "V3A heritage_element α 0.63")
check(a["V3B"]["heritage_element"]["a"] == 0.25, "V3B heritage_element α 0.25")
check(a["V3A_aliased"]["heritage_element"]["a"] == 0.86, "V3A heritage_element α 0.86 with spelling variants merged")
check(len(a["V3A"]) == len(a["V3B"]) == 10, "ten variables in each α table")
check({k: a["V3A"]["hallyu_any"][k] for k in ("a", "lo", "hi")} == {"a": 0.99, "lo": 0.96, "hi": 1.0}, "V3A hallyu_any α 0.99 (0.96–1.00)")
check({k: a["V3B"]["bridge_or_umbrella"][k] for k in ("a", "lo", "hi")} == {"a": 0.65, "lo": 0.41, "hi": 0.84}, "V3B bridge_or_umbrella α 0.65 (0.41–0.84)")
check(all({"a", "lo", "hi", "n"} <= set(v) for s in ("V3A", "V3B") for v in a[s].values()), "every α carries its CI and n")

check([h["id"] for h in d["hypotheses"]] == ["H1", "H2", "H3", "H4", "H5"], "five hypotheses")
check(all(h["verdict"] for h in d["hypotheses"]), "every hypothesis has a verdict")
check(sum(h["verdict"].startswith("REFUTED") for h in d["hypotheses"]) == 4, "four of five refuted")

# Expected marks pinned from the V3A/V3B "Both languages" tables, one per claim (mark = lowest V3A α among the
# claim's codes, capped at tentative when flagged; flag = any V3B α < 0.667; no checked code = unchecked)
want_marks = {"C1": ("reliable", False, None), "C2": ("unchecked", False, None), "C3": ("reliable", False, None),
              "C4": ("caution", True, 0.25), "C5": ("reliable", False, None), "C6": ("unchecked", False, None),
              "C7": ("unchecked", False, None), "C8": ("reliable", False, None), "C9": ("reliable", False, None),
              "C10": ("tentative", True, 0.65), "C11": ("unchecked", False, None), "C12": ("tentative", False, None),
              "C13": ("tentative", False, None), "C14": ("unchecked", False, None), "C15": ("unchecked", False, None),
              "C16": ("unchecked", False, None)}
claims = [c for fd in d["findings"] for c in fd["claims"]]
check([fd["id"] for fd in d["findings"]] == ["F1", "F2", "F3", "F4", "F5", "F6"], "six findings F1–F6")
check([c["id"] for c in claims] == list(want_marks), f"{len(claims)} claims C1–C16 in order")
check(d["draft"] is True, "findings text still marked draft (gate O4)")
for c in claims:
    m, flag, sup = want_marks[c["id"]]
    check(c["mark"] == m and c["supplement_flag"] is flag and c.get("supplement_alpha") == sup,
          f"{c['id']}: mark {c['mark']}, flag {c['supplement_flag']} == {m}, {flag}")
    check(all(v in a["V3A"] for v in c["variables"]), f"{c['id']}: codes are α-table keys")
    check(bool(c["variables"]) or bool(c.get("unvalidated")), f"{c['id']}: an unchecked claim says why")
    check(c["evidence"] and c["denominator"], f"{c['id']}: has evidence and a denominator")
    # every evidence fragment is in its deposit file (the view script enforces this too; checked here independently)
    for e in c["evidence"] + c.get("sensitivity_evidence", []):
        text = open(f"{DEP}/{e['file']}", encoding="utf-8").read()
        check(e["match"] in text, f"{c['id']}: {e['label']!r} found in {e['file']}")
check("heritage_mode" in next(c for c in claims if c["id"] == "C6")["unvalidated"], "C6 names heritage_mode as unchecked")
check("domains" in next(c for c in claims if c["id"] == "C2")["unvalidated"], "C2 says the domain codes are unchecked")

# the article's verdicts (table 2) agree with the deposit's frozen verdicts
P = d["propositions"]
check([x["id"] for x in P] == ["H1", "H2", "H3", "H4", "H5"], "five propositions in the article's wording")
for x in P:
    check(x["verdict"].startswith("Supported") == x["deposit_verdict"].startswith("SUPPORTED"), f"{x['id']}: article and deposit verdicts agree")

# figures 2–4 equal their deposited source data
with open(f"{DEP}/results/figures/source_data/fig2_source.csv", encoding="utf-8") as f:
    f2 = list(csv.DictReader(f))
check([(r["category"], float(r["2022–26"])) for r in f2] == [(r["category"], r["2022–26"]) for r in d["fig2"]], "fig2 rows equal fig2_source.csv")
check([sum(r[k] for k in ("no Hallyu", "other role", "co-located", "bridged", "umbrella")) for r in d["fig3a"]] == [75, 17, 69],
      "fig3a relations add up to the heritage editions 75 / 17 / 69")
with open(f"{DEP}/results/tables/editions_by_year.csv", encoding="utf-8") as f:
    yrs = list(csv.DictReader(f))
check([(int(r["year"]), int(r["editions"]), int(r["heritage"])) for r in yrs] == [(y["year"], y["editions"], y["heritage"]) for y in d["timeline"]["years"]],
      "timeline equals editions_by_year.csv")
check(sum(y["editions"] for y in d["timeline"]["years"]) == d["counts"]["editions"], "timeline years add up to the 589 editions")
check(d["timeline"]["partial_year"] == 2026, "2026 is marked partial")

def links_ok(links):
    return all(v and "pending" not in str(v).lower() for v in links.values())

check(links_ok(d["links"]), "links hold no empty or pending value")
check("article_doi" not in d["links"], "no article DOI until it exists")

before = open("src/data/kcci.json", "rb").read()
with tempfile.TemporaryDirectory() as t:
    out = os.path.join(t, "kcci.json")
    subprocess.run(["node", "scripts/kcci-views.mjs"], check=True,
                   env={**os.environ, "KCCI_TEST_DOI": "10.0000/test", "KCCI_OUT": out})
    regen = json.load(open(out, encoding="utf-8"))
    t_links = regen.pop("links")
    check(t_links.get("article_doi") == "10.0000/test" and links_ok(t_links), "KCCI_TEST_DOI sets links.article_doi")
    check(regen == {k: v for k, v in d.items() if k != "links"}, "kcci.json equals a fresh build from the deposit (links aside)")
check(open("src/data/kcci.json", "rb").read() == before, "test run left src/data/kcci.json byte-identical")
pub = "public/data/kcci-heritage"
srcs = {"fig1_source.csv": "results/figures/source_data/fig1_source.csv", "fig2_source.csv": "results/figures/source_data/fig2_source.csv",
        "fig3_source.csv": "results/figures/source_data/fig3_source.csv", "editions_by_year.csv": "results/tables/editions_by_year.csv"}
check(sorted(os.listdir(pub)) == sorted(srcs), f"only the figure sources are copied to public/ ({os.listdir(pub)})")
for name, rel in srcs.items():
    check(open(f"{pub}/{name}", "rb").read() == open(f"{DEP}/{rel}", "rb").read(), f"public {name} is byte-identical to the v1.1 deposit")
