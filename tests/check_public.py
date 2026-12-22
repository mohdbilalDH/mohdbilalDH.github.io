"""Public-build gate (decisions D21, D27, D28): run on dist/ from a plain `npm run build`.

D28: texts awaiting copyright permission are listed in ../장한/research/13_permission_pending.csv, one flag each.
  - PUBLISH WITH NOTICE: every page that shows the text carries the notice (data-pending="<key>") and its source
    credit; its records in the JSON download carry the key; its issue-1 records carry a TEI rights note.
  - WITHHOLD: no line of it may appear anywhere in the public build.
Texts withheld by D08 or the rights register (11_rights_assessment.csv) are probed the same way. Probes are read
at run time from the research build's full text (../장한/edition/data/items.json) and the private files, so this
script carries no restricted text. Also fails if src/data/jh/pending.json does not match the register (the edition
was not rebuilt), if the private folder is tracked, or on a dead internal link."""
import csv, html, json, re, subprocess, sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "dist"
PRIV = ROOT / "src/data/jh/private"
RES = ROOT.parent / "장한"
REG = RES / "research/13_permission_pending.csv"
FULL = RES / "edition/data/items.json"
bad = []
if not (REG.exists() and FULL.exists()):
    sys.exit(f"cannot check: the research repo is not at {RES} (needs {REG.name} and edition/data/items.json)")

reg = list(csv.DictReader(REG.open(encoding="utf-8")))
gen = json.loads((ROOT / "src/data/jh/pending.json").read_text())
if [(r["key"], r["flag"], r["credit"]) for r in reg] != [(r["key"], r["flag"], r["credit"]) for r in gen]:
    bad.append("src/data/jh/pending.json does not match 13_permission_pending.csv: run build_edition.py --site")
full = json.loads(FULL.read_text())  # every record with its whole text, before any withholding
fullby = {i["id"]: i for v in full.values() for i in v}
site = json.loads((ROOT / "src/data/jh/items.json").read_text())
siteby = {i["id"]: i for v in site.values() for i in v}
body = lambda blocks: {l.strip() for b in blocks if b["kind"] not in ("title", "byline", "caption") for l in b["lines"]}
slug = lambda i: i.replace(".", "-")

# probes: text that must not be public
probes = set()
for r in (r for r in reg if r["flag"] == "WITHHOLD"):
    k = r["key"]
    if k in full:
        probes |= body(b for i in full[k] for b in i["blocks"])
    elif k in fullby:
        probes |= body(fullby[k]["blocks"])
    else:
        probes |= body(b for i in fullby.values() for b in i["blocks"] if b.get("pending") == k)
    if k == "jh02" and (PRIV / "versions-jh02.json").exists():
        # reading aids of body blocks only: an aid for a title block restates the public catalogue title
        for iid, v in json.loads((PRIV / "versions-jh02.json").read_text()).items():
            kinds = [b["kind"] for b in fullby[iid]["blocks"]] if iid in fullby else []
            probes |= {l.strip() for n, b in v["blocks"].items()
                       if not (n.isdigit() and int(n) < len(kinds) and kinds[int(n)] in ("title", "byline", "caption"))  # keys are 0-based block indexes
                       for x in ("ko", "en") for l in b.get(x, [])}
for iid, i in siteby.items():
    if i.get("withheld"):
        probes |= body(fullby[iid]["blocks"])
        bad += [f"src/data/jh/items.json {iid} is withheld but carries text"] if body(i["blocks"]) else []
# a line the published text also prints (e.g. shared colophon wording) is the published text's
own = {l.strip() for i in siteby.values() for b in i.get("blocks", []) for l in b["lines"]}
own |= {l.strip() for v in json.loads((ROOT / "src/data/jh/versions.json").read_text()).values() for b in v["blocks"].values() for x in ("ko", "en") for l in b.get(x, [])}
# catalogue titles and bylines are public under every flag (D21), and so is their modern-Korean form in the aids
own |= {re.sub(r"<[^>]+>", "", i.get(x) or "").strip() for i in siteby.values() for x in ("title", "byline")}
own_text = "\n".join(own)
probes = {p for p in probes if len(p) >= 20 and not re.fullmatch(r"[\W\d_]+", p) and p not in own_text}

# 1. no restricted line anywhere in the public build
for f in D.rglob("*"):
    if f.suffix in {".html", ".json", ".xml", ".js", ".txt", ".css"}:
        t = f.read_text(errors="ignore")
        hit = next((p for p in probes if p in t), None)
        if hit:
            bad.append(f"dist/{f.relative_to(D)} contains withheld text: {hit[:12]}…")

# 2. issue 2: text pages and download only while its flag publishes it
dl = json.loads((D / "janghan/data/v2/items.json").read_text())
flag = {r["key"]: r["flag"] for r in reg}
if flag.get("jh02") != "PUBLISH WITH NOTICE":
    bad += [f"page exists: {p.relative_to(D)}" for p in (D / "janghan/read").glob("jh02-*")]
    bad += [f"items.json jh02 {i['id']} carries text" for i in dl.get("jh02", []) if "blocks" in i]

# 3. every published pending text: notice and credit on each page that shows it, key in the download, TEI note
tei = (D / "janghan/data/v2/janghan-1927-01.tei.xml").read_text()
dlby = {i["id"]: i for v in dl.values() for i in v}
if not (D / "janghan/data/v2/pending.json").is_file():
    bad.append("dist/janghan/data/v2/pending.json missing")
for r in (r for r in gen if r["flag"] == "PUBLISH WITH NOTICE"):
    k = r["key"]
    ids = [i for i in r["items"] if not siteby.get(i, {}).get("withheld")]  # a record withheld by D08/the rights register stays withheld
    pages = {f"janghan/read/{slug(i)}/index.html" for i in ids}
    pages |= {"janghan/read/issue-1/index.html"} if any(i.startswith("jh01") for i in ids) else set()
    pages |= {"janghan/read/issue-2/index.html"} if k == "jh02" else set()
    for pg in sorted(pages):
        t = (D / pg).read_text() if (D / pg).is_file() else ""
        flat = html.unescape(re.sub(r"<[^>]+>", "", t))  # the credit is split into lang="ko" runs
        if not t:
            bad.append(f"{k}: page {pg} missing")
        elif f'data-pending="{k}"' not in t or r["credit"] not in flat:
            bad.append(f"{k}: {pg} lacks the permission notice or the source credit")
    for i in ids:
        rec = dlby.get(i, {})
        if "blocks" not in rec or k not in rec.get("pending", []):
            bad.append(f"{k}: download record {i} lacks its text or its pending key")
        if i.startswith("jh01"):
            div = re.search(rf'xml:id="{slug(i)}">(.*?)</div>', tei, re.S)
            if not div or 'type="rights"' not in div.group(1):
                bad.append(f"{k}: TEI record {i} lacks its rights note")

# 4. the private folder is never tracked
tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
bad += [f"tracked file {t} is in the private folder" for t in tracked if t.startswith("src/data/jh/private/")]

# 5. internal links resolve
for f in (D / "janghan").rglob("*.html"):
    for href in re.findall(r'href="(/[^"#?]*)', f.read_text()):
        p = D / unquote(href).lstrip("/")
        if not (p.is_file() or (p / "index.html").is_file() or p.with_suffix(".html").is_file()):
            bad.append(f"{f.relative_to(D)} links to missing {href}")

bad = sorted(set(bad))
pub = [r["key"] for r in gen if r["flag"] == "PUBLISH WITH NOTICE"]
print("\n".join(bad[:40]) or f"public build clean: {len(probes)} withheld lines probed; published with notice: {', '.join(pub) or 'none'}")
sys.exit(1 if bad else 0)
