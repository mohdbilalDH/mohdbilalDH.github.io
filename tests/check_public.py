"""Public-build gate (decisions D21, D27): run on dist/ from a plain `npm run build`.

Fails if restricted text reaches the public build or the git repository:
  - issue 2 as re-typeset in 2009, its reading aids and page notes (src/data/jh/private/, git-ignored);
  - the in-copyright song on scan 77 (private file in the research repo).
The probes are read from those private files at run time, so this script carries no restricted text.
Also fails on a page for an issue-2 text, issue-2 text in the JSON download, or a dead internal link."""
import json, re, subprocess, sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "dist"
PRIV = ROOT / "src/data/jh/private"
SONGS = ROOT.parent / "장한/edition/private/jh01-s077-s078-songs.md"
bad = []

# probes: every body line of 20+ characters from the private material
probes = set()
if (PRIV / "items-jh02.json").exists():
    for it in json.loads((PRIV / "items-jh02.json").read_text()):
        body = {str(n) for n, b in enumerate(it["blocks"]) if b["kind"] not in ("title", "byline", "caption")}
        probes |= {l.strip() for n, b in enumerate(it["blocks"]) if str(n) in body for l in b["lines"]}
        v = json.loads((PRIV / "versions-jh02.json").read_text()).get(it["id"], {"blocks": {}})
        probes |= {l.strip() for k, b in v["blocks"].items() if k in body for x in ("ko", "en") for l in b.get(x, [])}
if SONGS.exists():  # only the scan-77 song is restricted; scan 78 is published
    s77 = SONGS.read_text().split("## 2.")[0]
    probes |= {l.strip() for blk in re.findall(r"```\n(.*?)```", s77, re.S) for l in blk.splitlines()}
# a line issue 1 also prints (e.g. the shared colophon wording) is issue 1's to publish
own = {l.strip() for it in json.loads((ROOT / "src/data/jh/items.json").read_text())["jh01"] for b in it.get("blocks", []) for l in b["lines"]}
own |= {l.strip() for v in json.loads((ROOT / "src/data/jh/versions.json").read_text()).values() for b in v["blocks"].values() for x in ("ko", "en") for l in b.get(x, [])}
own_text = "\n".join(own)
probes = {p for p in probes if len(p) >= 20 and not re.fullmatch(r"[\W\d_]+", p) and p not in own_text}
if not probes:
    bad.append("no private material found to probe with: run build_edition.py --site first")

# 1. no issue-2 text pages; JSON download is catalogue only
bad += [f"page exists: {p.relative_to(D)}" for p in (D / "janghan/read").glob("jh02-*")]
d = json.loads((D / "janghan/data/v2/items.json").read_text())
bad += [f"items.json jh02 {i['id']} carries text" for i in d.get("jh02", []) if "blocks" in i]

# 2. no restricted line anywhere in the public build
for f in D.rglob("*"):
    if f.suffix in {".html", ".json", ".xml", ".js", ".txt", ".css"}:
        t = f.read_text(errors="ignore")
        hit = next((p for p in probes if p in t), None)
        if hit:
            bad.append(f"dist/{f.relative_to(D)} contains restricted text: {hit[:12]}…")

# 3. nor in any tracked file, nor anywhere in the history of this branch beyond origin/master
tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
bad += [f"tracked file {t} is in the private folder" for t in tracked if t.startswith("src/data/jh/private/")]
sample = sorted(probes, key=len, reverse=True)[:40]  # the longest lines: distinctive, few false alarms
for p in sample:
    r = subprocess.run(["git", "log", "--oneline", "-S", p, "origin/master..HEAD", "--", "."], cwd=ROOT, capture_output=True, text=True)
    if r.stdout.strip():
        bad.append(f"git history adds restricted text in: {r.stdout.split()[0]}")
        break

# 4. internal links resolve
for f in (D / "janghan").rglob("*.html"):
    for href in re.findall(r'href="(/[^"#?]*)', f.read_text()):
        p = D / unquote(href).lstrip("/")
        if not (p.is_file() or (p / "index.html").is_file() or p.with_suffix(".html").is_file()):
            bad.append(f"{f.relative_to(D)} links to missing {href}")

bad = sorted(set(bad))
print("\n".join(bad[:40]) or f"public build clean ({len(probes)} restricted lines probed; history checked)")
sys.exit(1 if bad else 0)
