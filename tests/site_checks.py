"""Site checks on a built site: static, no browser, no network. Usage: tests/site_checks.py [DIST]
(default DIST: dist/). Run by tests/run.sh on the public build, after check_public.py.

Why it is in the suite: on 24 Dec 2026 the suite ended "ALL PASSED" while the build carried 18 dead internal
links, a duplicate title and 12 descriptions over 165 characters. The SEO rules in the project CLAUDE.md had
no test. This script is those rules as a gate. It was adapted from 24dec/tools/site_checks.py.

Fails (exit 1) on:
  dead internal link     an href or src on this site that resolves to no file in the build
  dead fragment          a link to #id on a page of this site where no element carries that id
  dead redirect target   a redirect stub (meta refresh) whose target is not in the build
  missing title, duplicate title
  missing description, description over 165 characters (project rule: aim under 165)
  h1 count other than one, skipped heading level (h2 to h4 with no h3 between)
  image without an alt attribute (alt="" is allowed: it marks a decorative image)
  JSON-LD that does not parse, page without html lang
Reports without failing (all at 0 on 25 Dec 2026): duplicate description, image without width and height,
missing or wrong canonical, pages missing from or extra in the sitemap.
Redirect stubs are checked for their target only. Every failure line names the route; the line under each
group says where to repair it."""
import collections, json, re, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote

ROOT = Path(__file__).resolve().parent.parent
D = (Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist").resolve()
SITE = "https://mohdbilaldh.github.io"
MAX_DESC = 165
if not (D / "index.html").is_file():
    sys.exit(f"FAIL: no built site at {D} (run `npm run build` first, or pass the build folder)")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self.desc = None; self.canon = None; self.lang = None; self.refresh = None
        self.heads = []; self.ids = set(); self.links = []; self.imgs = []; self.ld = []
        self._in = None; self._buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"): self.ids.add(a["id"])
        if tag == "a" and a.get("name"): self.ids.add(a["name"])
        if tag == "html": self.lang = a.get("lang")
        elif tag == "title" and self._in is None: self._in = "title"; self._buf = []
        elif tag == "meta":
            if (a.get("name") or "").lower() == "description": self.desc = a.get("content")
            if (a.get("http-equiv") or "").lower() == "refresh": self.refresh = a.get("content")
        elif tag == "link":
            if (a.get("rel") or "").lower() == "canonical": self.canon = a.get("href")
            elif a.get("href"): self.links.append(("link", a["href"]))
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"): self._in = tag; self._buf = []
        elif tag == "a" and a.get("href") is not None: self.links.append(("a", a["href"]))
        elif tag == "img":
            self.imgs.append(a)
            if a.get("src"): self.links.append(("img", a["src"]))
        elif tag in ("script", "source", "iframe", "video", "audio") and a.get("src"):
            self.links.append((tag, a["src"]))
        if tag == "script" and (a.get("type") or "") == "application/ld+json": self._in = "ld"; self._buf = []

    def handle_endtag(self, tag):
        if self._in == "title" and tag == "title": self.title = "".join(self._buf).strip(); self._in = None
        elif self._in == "ld" and tag == "script": self.ld.append("".join(self._buf)); self._in = None
        elif self._in == tag and tag[0] == "h":
            self.heads.append((int(tag[1]), " ".join("".join(self._buf).split()))); self._in = None

    def handle_data(self, d):
        if self._in: self._buf.append(d)


def route(f):
    r = "/" + f.relative_to(D).as_posix()
    return r[: -len("index.html")] if r.endswith("/index.html") else r


def resolve(path):
    """Site path -> file in the build, or None (the way GitHub Pages resolves it)."""
    p = unquote(path).lstrip("/")
    cands = [D / p / "index.html"] if path.endswith("/") else [D / p, D / p / "index.html", D / (p + ".html")]
    return next((c for c in cands if c.is_file()), None)


pages = {}
for f in sorted(D.rglob("*.html")):
    p = Page(); p.feed(f.read_text(encoding="utf-8", errors="replace")); pages[route(f)] = p
real = {r: p for r, p in pages.items() if not p.refresh}
stubs = {r: p for r, p in pages.items() if p.refresh}
rep = collections.defaultdict(list)

for r, p in stubs.items():
    m = re.search(r"url=(.+)$", p.refresh or "", re.I)
    t = urlsplit(urljoin(SITE + r, m.group(1).strip())) if m else None
    if not t or (t.netloc == urlsplit(SITE).netloc and not resolve(t.path)):
        rep["redirect_dead"].append(f"{r} -> {p.refresh}")

for r, p in real.items():
    for kind, h in p.links:
        h = h.strip()
        if not h or h.startswith(("mailto:", "tel:", "javascript:", "data:", "blob:")): continue
        u = urlsplit(urljoin(SITE + r, h))
        if u.netloc and u.netloc != urlsplit(SITE).netloc: continue
        t = resolve(u.path)
        if not t:
            rep["dead_internal"].append(f"{r}: <{kind}> {h}"); continue
        if u.fragment and t.suffix == ".html":
            frag = unquote(u.fragment)
            if frag not in pages[route(t)].ids and not frag.startswith((":~:", "!")):
                rep["dead_fragment"].append(f"{r}: <{kind}> {h}")
    if not p.title: rep["no_title"].append(r)
    if not p.desc: rep["no_description"].append(r)
    elif len(p.desc) > MAX_DESC: rep["long_description"].append(f"{r}: {len(p.desc)} characters: {p.desc[:60]!r}…")
    if not p.lang: rep["no_lang"].append(r)
    if r != "/404.html":
        if not p.canon: rep["no_canonical"].append(r)
        elif urlsplit(p.canon).path != r: rep["canonical_mismatch"].append(f"{r}: {p.canon}")
    h1 = [h for h in p.heads if h[0] == 1]
    if len(h1) != 1: rep["h1_count"].append(f"{r}: {len(h1)} h1 {[t[:40] for _, t in h1]}")
    prev = 0
    for lv, tx in p.heads:
        if prev and lv > prev + 1: rep["heading_skip"].append(f"{r}: h{prev} then h{lv} {tx[:50]!r}")
        prev = lv
    for i in p.imgs:
        s = (i.get("src") or "")[:80]
        if "alt" not in i: rep["img_no_alt"].append(f"{r}: {s}")
        if not (i.get("width") and i.get("height")): rep["img_no_size"].append(f"{r}: {s}")
    for raw in p.ld:
        try: json.loads(raw)
        except Exception as e: rep["jsonld_error"].append(f"{r}: {e}")

for key, name in (("title", "dup_title"), ("desc", "dup_description")):
    seen = collections.defaultdict(list)
    for r, p in real.items():
        if getattr(p, key): seen[getattr(p, key)].append(r)
    for v, rs in seen.items():
        if len(rs) > 1: rep[name].append(f"{v[:70]!r} on {len(rs)} pages: {', '.join(rs[:6])}{' …' if len(rs) > 6 else ''}")

sm = set()
for x in D.glob("sitemap-*.xml"):
    if x.name != "sitemap-index.xml":
        sm |= {urlsplit(u).path for u in re.findall(r"<loc>([^<]+)</loc>", x.read_text())}
want = {r for r in real if r != "/404.html"}
rep["not_in_sitemap"] += sorted(want - sm)
rep["sitemap_extra"] += sorted(sm - want)

# name -> (label, where to repair). The rule for all of them: project CLAUDE.md, "SEO".
HARD = {
    "dead_internal": ("dead internal link", "the address is in no build output: correct the href or src in the page under src/pages or the component under src/components, or restore the page. Routes come from src/pages, redirect stubs from astro.config.mjs."),
    "dead_fragment": ("dead fragment (#id that no element on the target page carries)", "give the target element that id, or correct the link. Section ids of a project page are the `sections` list passed to ProjectNav."),
    "redirect_dead": ("dead redirect target", "the stub points at a page that is not built: correct the target in astro.config.mjs `redirects` (or in the stub under public/)."),
    "no_title": ("page without a title", "pass `title` to the Base layout in that page's .astro file."),
    "dup_title": ("duplicate title", "every page passes a unique `title` to Base: put what tells these pages apart (record id, name, section) into the title."),
    "no_description": ("page without a meta description", "pass `description` to the Base layout in that page's .astro file."),
    "long_description": (f"description over {MAX_DESC} characters", f"shorten the `description` the page passes to Base to {MAX_DESC} characters or fewer. If it is built from data, cut it where the page builds it, never by editing a data file."),
    "h1_count": ("h1 count other than one", "one h1 a page: the layout or the page header prints it; make any second one an h2."),
    "heading_skip": ("skipped heading level", "the heading named is more than one level below the one before it: change its level (not its look: style with a class)."),
    "img_no_alt": ("image without alt", "add `alt` to the img: a description, or alt=\"\" when the image is decoration."),
    "jsonld_error": ("JSON-LD that does not parse", "the page's application/ld+json script is not valid JSON: build it with JSON.stringify in Base.astro or Project.astro."),
    "no_lang": ("page without html lang", "the page does not use the Base layout or drops its `lang`."),
}
NOTE = {"dup_description": "duplicate description", "img_no_size": "image without width and height",
        "no_canonical": "page without a canonical link", "canonical_mismatch": "canonical is not the page's own address",
        "not_in_sitemap": "page missing from the sitemap", "sitemap_extra": "sitemap entry with no page"}

failed = [k for k in HARD if rep[k]]
for k in failed:
    label, fix = HARD[k]
    print(f"FAIL: {label}: {len(rep[k])}")
    for line in rep[k][:25]: print(f"    {line}")
    if len(rep[k]) > 25: print(f"    … and {len(rep[k]) - 25} more")
    print(f"    repair: {fix}")
for k, label in NOTE.items():
    if rep[k]:
        print(f"note: {label}: {len(rep[k])} (reported, not a failure)")
        for line in rep[k][:8]: print(f"    {line}")
if failed:
    sys.exit(1)
print(f"site checks clean: {len(real)} pages, {len(stubs)} redirect stubs; links, fragments, titles, descriptions, "
      f"headings, alt and JSON-LD")
