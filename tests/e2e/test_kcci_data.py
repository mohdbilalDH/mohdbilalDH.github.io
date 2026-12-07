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

# Expected marks pinned from the V3A/V3B "Both languages" tables (mark = lowest V3A α, capped at tentative when flagged; flag = any V3B α < 0.667)
want_marks = {"F1": ("reliable", False, None), "F2": ("caution", True, 0.25),
              "F3": ("tentative", True, 0.65), "F4": ("tentative", False, None)}
check([fd["id"] for fd in d["findings"]] == list(want_marks), "four findings F1–F4")
for fd in d["findings"]:
    m, flag, sup = want_marks[fd["id"]]
    check(fd["variables"] and all(v in a["V3A"] for v in fd["variables"]), f"{fd['id']}: variables are α-table keys")
    check(fd["mark"] == m and fd["supplement_flag"] is flag and fd.get("supplement_alpha") == sup,
          f"{fd['id']}: mark {fd['mark']}, flag {fd['supplement_flag']} == {m}, {flag}")
    check(fd["draft"] is True and "Lowest α" not in fd["detail"] and fd["detail"].startswith("Random-sample α"), f"{fd['id']}: detail states the random-sample α")
    check(("supplement α" in fd["detail"]) is flag, f"{fd['id']}: detail gives the supplement α only when flagged")
    check(not fd.get("unvalidated") or fd["unvalidated"] in fd["detail"], f"{fd['id']}: unvalidated note in detail")
check("heritage_mode" in d["findings"][1]["unvalidated"], "F2 names heritage_mode as unvalidated")
check("domain" in d["findings"][0]["unvalidated"], "F1 names the programme domains as unvalidated")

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
check(sorted(os.listdir(pub)) == ["fig1_source.csv"], f"only the figure source is copied to public/ ({os.listdir(pub)})")
check(open(f"{pub}/fig1_source.csv", "rb").read() == open(f"{DEP}/results/figures/source_data/fig1_source.csv", "rb").read(),
      "public fig1_source.csv is byte-identical to the v1.1 deposit")
