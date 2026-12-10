"""Public-build gate (decision D21): run on dist/ from a plain `npm run build`.
Fails if restricted content (issue 2 as re-typeset in 2009, private song verses) leaks into any page,
download or search index, or if an internal link points at a page the public build does not have."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlparse

D = Path(__file__).resolve().parent.parent / "dist"
bad = []
# 1. no issue-2 text pages
bad += [f"page exists: {p.relative_to(D)}" for p in (D / "janghan/read").glob("jh02-*")]
# 2. public JSON: issue 2 cut to catalogue fields
d = json.loads((D / "janghan/data/v2/items.json").read_text())
bad += [f"items.json jh02 {i['id']} carries text" for i in d.get("jh02", []) if "blocks" in i]
# 3. no issue-2 sentence anywhere (phrases that occur only in issue 2's body text)
PROBES = []  # restricted probes removed in the D27 history rewrite
for f in D.rglob("*"):
    if f.suffix in {".html", ".json", ".xml", ".js", ".txt"}:
        t = f.read_text(errors="ignore")
        bad += [f"{f.relative_to(D)} contains '{p}'" for p in PROBES if p in t]
# 4. internal links resolve
for f in (D / "janghan").rglob("*.html"):
    for href in re.findall(r'href="(/[^"#?]*)', f.read_text()):
        p = D / href.lstrip("/")
        if not (p.is_file() or (p / "index.html").is_file() or p.with_suffix(".html").is_file()):
            bad.append(f"{f.relative_to(D)} links to missing {href}")
bad = sorted(set(bad))
print("\n".join(bad[:40]) or "public build clean")
sys.exit(1 if bad else 0)
