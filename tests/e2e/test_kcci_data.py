# kcci.json is derived from the deposit, not typed: counts, the hero figure, the α tables, the
# reliability marks and the links. Plain Python (no browser); listed by tests/run.sh like the others.
import csv, json, os, subprocess, tempfile
from _lib import check

DEP = os.environ.get("KCCI_DEP", "../DH-3 KCCI Heritage Programme/deposit/kcci_programme_corpus_2012-2026")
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
check(d["figure"] == rows, f"figure rows equal fig1_source.csv ({len(rows)} rows)")

a = d["alpha"]
check(a["V3A"]["heritage_element"]["a"] == 0.63, "V3A heritage_element α 0.63")
check(a["V3B"]["heritage_element"]["a"] == 0.25, "V3B heritage_element α 0.25")
check(a["V3A_aliased"]["heritage_element"]["a"] == 0.86, "V3A heritage_element α 0.86 with spelling variants merged")
check(all({"a", "lo", "hi", "n"} <= set(v) for s in ("V3A", "V3B") for v in a[s].values()), "every α carries its CI and n")

check([h["id"] for h in d["hypotheses"]] == ["H1", "H2", "H3", "H4", "H5"], "five hypotheses")
check(all(h["verdict"] for h in d["hypotheses"]), "every hypothesis has a verdict")
check(sum(h["verdict"].startswith("REFUTED") for h in d["hypotheses"]) == 4, "four of five refuted")

def rule(x):
    return "reliable" if x >= 0.80 else "tentative" if x >= 0.667 else "caution"

check(3 <= len(d["findings"]) <= 4, "three or four findings")
for fd in d["findings"]:
    low = min(a[s][v]["a"] for v in fd["variables"] for s in ("V3A", "V3B") if v in a[s])
    check(fd["variables"] and all(v in a["V3A"] for v in fd["variables"]), f"{fd['id']}: variables are α-table keys")
    check(fd["mark"] == rule(low), f"{fd['id']}: mark {fd['mark']} follows the rule (lowest α {low})")
    check(fd["detail"].strip() != "", f"{fd['id']}: detail stated")

def links_ok(links):
    return all(v and "pending" not in str(v).lower() for v in links.values())

check(links_ok(d["links"]), "links hold no empty or pending value")
check("article_doi" not in d["links"], "no article DOI until it exists")

with tempfile.TemporaryDirectory() as t:
    out = os.path.join(t, "kcci.json")
    subprocess.run(["node", "scripts/kcci-views.mjs"], check=True,
                   env={**os.environ, "KCCI_TEST_DOI": "10.0000/test", "KCCI_OUT": out})
    t_links = json.load(open(out, encoding="utf-8"))["links"]
    check(t_links.get("article_doi") == "10.0000/test" and links_ok(t_links), "KCCI_TEST_DOI sets links.article_doi")
check("article_doi" not in json.load(open("src/data/kcci.json", encoding="utf-8"))["links"], "test run left src/data/kcci.json alone")
