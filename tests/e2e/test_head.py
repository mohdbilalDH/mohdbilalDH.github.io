# The head of every page, and the trail of a project sub-page.
#
# Share cards. scripts/make-og.mjs draws one card for the site and one for each project and lists them in
# src/data/og.json. A page carries the card of the project its address belongs to, any other page the
# site's card, and the words printed on a card are given again as the image's alt text. This script checks
# that on every page of the sitemap, that each card file is the one the list describes (1200x630, under
# 300 KB), and that every line printed on a card can be read on the site: a card says nothing new.
#
# Icons and fonts. Every page offers the 32px favicon.ico, the SVG icon and the 180px touch icon, and asks
# for the three Latin text faces and no more.
#
# Language. Every page is English except the Korean CV, whose header, footer and skip link are marked as
# English inside a Korean document. The two CV pages name each other as the same page in two languages.
#
# Trail. A project sub-page lists its project (a person record: its project, then the register) between
# Projects and itself in its BreadcrumbList, and where the page shows a back link, that link opens the
# page the list names just before this one. Every sub-page shows that link, once, above its h1: the three
# method and data pages, the two explore pages and each person record (BackLink.astro). Its words are the
# name the list gives that step, or the words the page was published with where those were kept.
#
# Citation metadata. The year and the page range in the citation_* tags are the ones printed on the page.
import hashlib
import json
import re
import struct
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

from _lib import Browser, BASE, ROUTES, check

SITE = Path(__file__).resolve().parents[2]
OG = json.loads((SITE / "src" / "data" / "og.json").read_text(encoding="utf-8"))
ORIGIN = "https://mohdbilaldh.github.io"
PNG = b"\x89PNG\r\n\x1a\n"
CARD_MAX = 300 * 1024
WIDTHS = [320, 390, 768, 1024, 1440, 1500]


class Head(HTMLParser):
    """The language of a document, its meta and link tags, and its JSON-LD blocks. From the body, only the
    shared back link (p.backlink): where each one leads and what it says."""

    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.lang, self.meta, self.links, self.jsonld, self._ld = None, {}, [], [], None
        self.back, self._line, self._a = [], False, False
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "meta" and (a.get("property") or a.get("name")):
            self.meta.setdefault(a.get("property") or a.get("name"), []).append(a.get("content"))
        elif tag == "link":
            self.links.append(a)
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._ld = []
        elif tag == "p" and "backlink" in (a.get("class") or "").split():
            self._line = True
        elif tag == "a" and self._line:
            self.back.append([a.get("href"), ""])
            self._a = True

    def handle_data(self, data):
        if self._ld is not None:
            self._ld.append(data)
        if self._a:
            self.back[-1][1] += data

    def handle_endtag(self, tag):
        if tag == "script" and self._ld is not None:
            self.jsonld.append(json.loads("".join(self._ld)))
            self._ld = None
        elif tag == "a":
            self._a = False
        elif tag == "p":
            self._line = False

    def one(self, key):
        """The content of a meta tag that must occur exactly once (None otherwise)."""
        v = self.meta.get(key, [])
        return v[0] if len(v) == 1 else None

    def crumbs(self):
        lists = [d for d in self.jsonld if d.get("@type") == "BreadcrumbList"]
        return [(i["position"], i["name"], urlparse(i["item"]).path) for i in lists[0]["itemListElement"]] if len(lists) == 1 else None


def card_for(path):
    """The card a page must carry: its project's, by address, or else the site's."""
    for c in OG.values():
        if c.get("href") and path.startswith(c["href"]):
            return c
    return OG["default"]


def png_size(body):
    return struct.unpack(">II", body[16:24]) if body[:8] == PNG and body[12:16] == b"IHDR" else None


def flat(s):
    return re.sub(r"\s+", " ", s)


with Browser() as b:
    p = b.page()
    get = lambda path: p.request.get(BASE + path)

    # ---- every page: the sitemap, plus the routes the other scripts visit (the 404 page among them) ----
    index = get("/sitemap-index.xml").text()
    paths = []
    for sm in re.findall(r"<loc>([^<]+)</loc>", index):
        paths += [urlparse(u).path for u in re.findall(r"<loc>([^<]+)</loc>", get(urlparse(sm).path).text())]
    check(len(paths) > 200 and len(set(paths)) == len(paths), f"the sitemap lists every page once ({len(paths)} pages)")
    paths += [r for r in ROUTES if r not in paths]
    heads = {path: Head(get(path).text()) for path in paths}

    # ---- the list of cards ----
    p.goto(BASE + "/projects/")
    p.wait_for_load_state("networkidle")
    slugs = p.eval_on_selector_all(".pcard[data-slug]", "els => els.map(e => e.dataset.slug)")
    check(sorted(slugs) == sorted(k for k in OG if k != "default") and len(slugs) == 5,
          f"one card for the site and one for each of the five projects: {sorted(OG)}")
    check(OG["default"]["image"] == "/og.png" and "href" not in OG["default"]
          and all(c["image"] == f"/og/{k}.png" and c["href"].endswith(f"/{k}/") for k, c in OG.items() if k != "default"),
          "each project's card is /og/<slug>.png and names the project's address; the site's card is /og.png")

    # ---- each card file is the one the list describes ----
    for key, c in OG.items():
        r = get(c["image"])
        body = r.body()
        check(r.status == 200 and png_size(body) == (1200, 630) == (c["width"], c["height"]), f"{c['image']}: a 1200x630 PNG")
        check(len(body) <= CARD_MAX, f"{c['image']}: {len(body)} bytes, under 300 KB")
        check(len(body) == c["bytes"] and hashlib.sha256(body).hexdigest() == c["sha256"],
              f"{c['image']}: the file is the one src/data/og.json describes (after a change to a title, a kind or the dates: npm run og)")
        check("\u2014" not in " ".join(c["lines"] + [c["alt"]]), f"{c['image']}: no em dash on the card or in its alt text")
        check(c["alt"].strip() and all(l.strip() for l in c["lines"]) and len(c["lines"]) >= 4, f"{c['image']}: alt text and printed lines recorded")

    # ---- a card says nothing new: every printed line can be read on the site ----
    def words(path):
        p.goto(BASE + path)
        p.wait_for_load_state("networkidle")
        head = p.evaluate("[document.title, ...[...document.head.querySelectorAll('meta[content]')].map(e => e.content),"
                          " ...[...document.head.querySelectorAll('link[rel=canonical]')].map(e => e.href)].join('\\n')")
        return flat(p.locator("body").text_content() + "\n" + head)

    common = words("/") + " " + words("/projects/")
    for key, c in OG.items():
        own = words(c["href"]) if "href" in c else ""
        missing = [l for l in c["lines"] if l not in own and l not in common]
        check(missing == [], f"{c['image']}: every line on the card is on the project's page, the home page or the projects page: {missing}")
        title = flat(p.locator("main h1").first.text_content()).strip() if "href" in c else None
        check(c["lines"][0] in own if "href" in c else c["lines"][0] in words("/"),
              f"{c['image']}: the card's title line is on the page it stands for ({c['lines'][0]!r}; h1 {title!r})")
        # the alt text gives the card's words and no others
        rest = c["alt"]
        for l in sorted(c["lines"], key=len, reverse=True):
            rest = rest.replace(l, " ")
        check(re.sub(r"[\s.,]", "", rest) == "", f"{c['image']}: the alt text is made of the card's own lines ({rest.strip()!r} left over)")

    # ---- every page carries its card, with the alt text ----
    bad = {k: [] for k in ("image", "twitter", "alt", "size", "icons", "preload", "lang", "alternate")}
    for path, h in heads.items():
        c = card_for(path)
        img = h.one("og:image")
        if img != ORIGIN + c["image"]:
            bad["image"].append((path, img))
        if h.one("twitter:image") != img or h.one("twitter:card") != "summary_large_image":
            bad["twitter"].append(path)
        if not c["alt"] or h.one("og:image:alt") != c["alt"] or h.one("twitter:image:alt") != c["alt"]:
            bad["alt"].append((path, h.one("og:image:alt")))
        if (h.one("og:image:width"), h.one("og:image:height")) != ("1200", "630"):
            bad["size"].append(path)
        icons = [(l.get("href"), l.get("sizes"), l.get("type")) for l in h.links if l.get("rel") in ("icon", "apple-touch-icon")]
        if icons != [("/favicon.ico", "32x32", None), ("/favicon.svg", None, "image/svg+xml"), ("/apple-touch-icon.png", None, None)]:
            bad["icons"].append((path, icons))
        pre = [l for l in h.links if l.get("rel") == "preload"]
        if len(pre) != 3 or any(l.get("as") != "font" or not l.get("href", "").endswith(".woff2") or "crossorigin" not in l for l in pre):
            bad["preload"].append((path, len(pre)))
        if h.lang != ("ko" if path == "/cv/ko/" else "en"):
            bad["lang"].append((path, h.lang))
        alt = {l.get("hreflang"): l.get("href") for l in h.links if l.get("rel") == "alternate"}
        if alt != ({"en": ORIGIN + "/cv/", "ko": ORIGIN + "/cv/ko/"} if path in ("/cv/", "/cv/ko/") else {}):
            bad["alternate"].append((path, alt))
    n = len(heads)
    check(bad["image"] == [], f"all {n} pages: og:image is the page's own card, as an absolute address: {bad['image'][:4]}")
    check(bad["twitter"] == [], f"all {n} pages: twitter:image is the same card, shown large: {bad['twitter'][:4]}")
    check(bad["alt"] == [], f"all {n} pages: og:image:alt and twitter:image:alt give the words on the card: {bad['alt'][:4]}")
    check(bad["size"] == [], f"all {n} pages: the card's size is declared as 1200 by 630: {bad['size'][:4]}")
    check(bad["icons"] == [], f"all {n} pages: favicon.ico (32px), the SVG icon and the touch icon, in that order: {bad['icons'][:2]}")
    check(bad["preload"] == [], f"all {n} pages: three font preloads, no more: {bad['preload'][:4]}")
    check(bad["lang"] == [], f"all {n} pages: the document is English, the Korean CV Korean: {bad['lang'][:4]}")
    check(bad["alternate"] == [], f"all {n} pages: only the two CV pages name another language version, and each names both: {bad['alternate'][:4]}")
    for key, c in OG.items():
        if "href" in c:
            under = [path for path in heads if path.startswith(c["href"])]
            check(under and all(heads[path].one("og:image") == ORIGIN + c["image"] for path in under),
                  f"{c['href']} and the {len(under) - 1} pages under it carry {c['image']}")
    check(heads["/"].one("og:image") == ORIGIN + "/og.png" and heads["/no-such-page/"].one("og:image") == ORIGIN + "/og.png",
          "the home page and the 404 page carry the site's card")

    # ---- the icon files ----
    ico = get("/favicon.ico").body()
    reserved, kind, count = struct.unpack("<HHH", ico[:6])
    w, h_, _, _, _, _, size, offset = struct.unpack("<BBBBHHII", ico[6:22])
    check((reserved, kind, count) == (0, 1, 1) and (w, h_) == (32, 32) and png_size(ico[offset:offset + size]) == (32, 32),
          f"favicon.ico holds one 32px image ({len(ico)} bytes)")
    touch = get("/apple-touch-icon.png").body()
    check(png_size(touch) == (180, 180), "apple-touch-icon.png is 180px square")
    check(touch[25] in (0, 2) and b"tRNS" not in touch, "the touch icon has no transparency (iOS would fill it with black)")
    check(get("/favicon.svg").status == 200, "favicon.svg is still served")

    # ---- the Korean CV: a Korean document with English chrome, drawn exactly like the English one ----
    def chrome(path, width):
        pg = b.page(width, 900)
        pg.goto(BASE + path)
        pg.wait_for_load_state("networkidle")
        pg.evaluate("document.fonts.ready")
        out = pg.evaluate("""() => {
          const lang = (s) => document.querySelector(s).closest('[lang]').lang;
          const box = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round); };
          const f = document.querySelector('footer.site-footer').getBoundingClientRect();
          return { doc: document.documentElement.lang,
                   lang: { skip: lang('.skip-link'), header: lang('header.site-header'), nav: lang('header.site-header a'),
                           h1: lang('main h1'), main: lang('main'), footer: lang('footer.site-footer') },
                   header: box('header.site-header'), main: box('main').slice(0, 3),
                   footer: [Math.round(f.left), Math.round(f.width), Math.round(f.height)],
                   under: Math.round(document.documentElement.scrollHeight - (f.bottom + scrollY)),
                   overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        pg.context.close()
        return out

    for width in (375, 1280):
        en, ko = chrome("/cv/", width), chrome("/cv/ko/", width)
        check(ko["doc"] == "ko" and ko["lang"] == {"skip": "en", "header": "en", "nav": "en", "h1": "ko", "main": "ko", "footer": "en"},
              f"{width}px: the Korean CV is a Korean document whose header, footer and skip link are marked English: {ko['lang']}")
        check(en["doc"] == "en" and set(en["lang"].values()) == {"en"}, f"{width}px: the English CV is English throughout")
        check(ko["header"] == en["header"] and ko["main"] == en["main"] and ko["footer"] == en["footer"] and ko["under"] == en["under"] == 0,
              f"{width}px: marking the chrome as English moves nothing: header {ko['header']}, main {ko['main']}, footer {ko['footer']}")
        check(ko["overflow"] <= 0, f"{width}px: the Korean CV does not scroll sideways")
    for path in ("/cv/", "/cv/ko/"):
        own = [l.get("href") for l in heads[path].links if l.get("rel") == "canonical"]
        check(own == [ORIGIN + path], f"{path}: its own language version is its canonical address")

    # ---- the trail of a project page ----
    project = lambda path: next((c["href"] for c in OG.values() if c.get("href") and path.startswith(c["href"])), None)
    # A back link reads "← " and then the name the page's list gives the step before the page. Two kinds of
    # page took the shared link on 26 Dec 2026 with the words they were published with, which name that same
    # step another way: the Buddhist Bridges explore page, and every person record.
    PEOPLE = "/projects/buddhist-bridges/people/"
    kept = lambda path: "The register" if path.startswith(PEOPLE) else {"/projects/buddhist-bridges/explore/": "Five bridges, one silence"}.get(path)
    for path in [r for r in ROUTES if r.startswith("/projects/") and r != "/projects/"]:
        items = heads[path].crumbs()
        check(items is not None and [i[0] for i in items] == list(range(1, len(items) + 1)), f"{path}: one BreadcrumbList, numbered in order")
        check([(i[1], i[2]) for i in items[:2]] == [("Home", "/"), ("Projects", "/projects/")] and items[-1][2] == path,
              f"{path}: the list runs Home, Projects ... this page")
        p.goto(BASE + path)
        p.wait_for_load_state("networkidle")
        back = p.locator(".backlink a")
        if path == project(path):
            check(len(items) == 3 and back.count() == 0, f"{path}: a project's own page is the third and last step, with no back link")
            continue
        check(back.count() == 1, f"{path}: one back link")
        name = flat(back.text_content()).strip()
        check(name.startswith("← ") and len(items) >= 4 and items[-2][2] == back.get_attribute("href"),
              f"{path}: the back link opens the page the list names before this one ({items[-2][2]})")
        check(items[2][2] == project(path), f"{path}: the project comes right after Projects")
        check(name[2:] == (kept(path) or items[-2][1]),
              f"{path}: the back link reads {name!r}: the name of the step before this page ({items[-2][1]!r}), or the words the page was published with")
        check(p.locator("main .back, main .breadcrumb").count() == 0, f"{path}: no older back link of the page's own beside it")
        # a step under the project is named by the title of the page it stands for
        for step, address in [(i[1], i[2]) for i in items[3:-1]]:
            p.goto(BASE + address)
            p.wait_for_load_state("networkidle")
            title = flat(p.locator("main h1").first.text_content()).strip()
            check(step == title, f"{path}: the step for {address} carries that page's title ({step!r})")

    # ---- every sub-page of a project in the sitemap, the person records among them ----
    subs = [path for path in heads if path.startswith("/projects/") and project(path) not in (None, path)]
    people = [path for path in subs if path.startswith(PEOPLE)]
    wrong, names = [], {}
    for path in subs:
        items, links = heads[path].crumbs(), [(href, flat(text).strip()) for href, text in heads[path].back]
        if (items is None or [i[0] for i in items] != list(range(1, len(items) + 1))
                or [(i[1], i[2]) for i in items[:2]] != [("Home", "/"), ("Projects", "/projects/")]
                or len(items) != (5 if path in people else 4) or items[2][2] != project(path) or items[-1][2] != path
                or (path in people and items[3][2] != "/projects/buddhist-bridges/explore/")
                or links != [(items[-2][2], "← " + (kept(path) or items[-2][1]))]):
            wrong.append((path, links))
            continue
        for i in items[2:-1]:
            names.setdefault(i[2], set()).add(i[1])
    check(wrong == [] and len(people) > 1 and len(subs) - len(people) == 5,
          f"all {len(subs)} project sub-pages ({len(people)} person records): Home, Projects, the project (a record: then the register), the page; "
          f"one back link, which opens the step before the page: {wrong[:3]}")
    check(names and all(len(v) == 1 for v in names.values()),
          f"a page has one name in every list that passes through it: {sorted((k, sorted(v)) for k, v in names.items())}")

    # ---- the back link of every sub-page among the routes: above the title, a 44px target, at every width ----
    # For each page: the page its link opens, and the block whose top the link line opens. That block is the page,
    # except on the map page, where the title and its link are in the sheet under the map.
    BACK = {
        "/projects/hallyu-indian-press/data/": ("/projects/hallyu-indian-press/", "main"),
        "/projects/buddhist-bridges/data/": ("/projects/buddhist-bridges/", "main"),
        "/projects/hallyu-india-events/data/": ("/projects/hallyu-india-events/", "main"),
        "/projects/buddhist-bridges/explore/": ("/projects/buddhist-bridges/", "main"),
        "/projects/buddhist-bridges/people/P-0001/": ("/projects/buddhist-bridges/explore/", "main"),
        "/projects/hallyu-india-events/explore/": ("/projects/hallyu-india-events/", "main .sheet"),
    }
    check(sorted(BACK) == sorted(r for r in ROUTES if r in subs), f"the sub-pages among the routes are the {len(BACK)} measured here")
    for path, (opens, block) in BACK.items():
        order = ["/", "/projects/", project(path)] + ([opens] if opens != project(path) else []) + [path]
        check([i[2] for i in heads[path].crumbs()] == order,
              f"{path}: Home, Projects, the project, {'the register, ' if len(order) == 5 else ''}this page ({len(order)} steps)")
        for width in WIDTHS:
            pg = b.page(width, 900)
            pg.goto(BASE + path)
            pg.wait_for_load_state("networkidle")
            g = pg.evaluate("""(block) => {
              const a = document.querySelector('.backlink a'), h = document.querySelector('main h1'), line = a.parentElement;
              a.scrollIntoView({ block: 'center', behavior: 'instant' });
              const r = a.getBoundingClientRect(), q = h.getBoundingClientRect(), s = getComputedStyle(a);
              // The block under the link line: the first line of the title block where the title is a band of its
              // own (an eyebrow, or the h1), otherwise what follows the line (the h1, or a record's identifier).
              const under = (line.classList.contains('backlink--band') ? h.parentElement.firstElementChild : line.nextElementSibling).getBoundingClientRect();
              // The box answers to the link up to its edges: 1px inside the upper and the lower one, no other
              // element (the title's first line of text, the block above) lies over it.
              const reach = (y) => a.contains(document.elementFromPoint(r.left + r.width / 2, y));
              return { links: document.querySelectorAll('.backlink a').length, old: document.querySelectorAll('main .breadcrumb, main .back').length,
                       height: r.height, width: r.width, left: Math.round(r.left), titleLeft: Math.round(q.left),
                       before: !!(a.compareDocumentPosition(h) & Node.DOCUMENT_POSITION_FOLLOWING), gap: Math.round(under.top - r.bottom),
                       title: Math.round(q.top - r.bottom), reach: reach(r.top + 1) && reach(r.bottom - 1),
                       top: Math.round(r.top - document.querySelector(block).getBoundingClientRect().top),
                       lines: Math.round(r.height / parseFloat(s.lineHeight)), href: a.getAttribute('href'),
                       overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth };
            }""", block)
            at = f"{path} at {width}px"
            check(g["links"] == 1 and g["old"] == 0, f"{at}: one back link, and no older one of the page's own")
            check(g["href"] == opens and g["before"] and g["gap"] >= 0 and g["title"] >= 0, f"{at}: it opens {opens} and stands above the title")
            check(g["height"] >= 44 and g["width"] >= 44 and g["reach"], f"{at}: the link is a 44px target, and the pointer finds it at its upper and its lower edge ({g['width']:.0f} x {g['height']:.0f})")
            check(g["left"] == g["titleLeft"], f"{at}: it starts on the title's left edge ({g['left']}px)")
            check(0 <= g["gap"] <= 32 and 0 <= g["top"] <= 48, f"{at}: no blank band around it ({g['top']}px above, {g['gap']}px to the block under it)")
            check(g["overflow"] <= 0, f"{at}: the page does not scroll sideways")
            pg.context.close()

    # ---- citation metadata: the year and the pages are the ones printed on the page ----
    for path in ["/projects/buddhist-bridges/", "/projects/hallyu-india-events/", "/projects/hallyu-indian-press/"]:
        h = heads[path]
        year, title = h.one("citation_publication_date"), h.one("citation_title")
        p.goto(BASE + path)
        p.wait_for_load_state("networkidle")
        text = flat(p.locator("main").text_content())
        check(title is not None and title in text, f"{path}: the citation title is printed on the page")
        after = text[text.index(title) + len(title):][:140]
        check(year is not None and re.fullmatch(r"(19|20)\d{2}", year) and year in after,
              f"{path}: citation_publication_date {year} is the year in the printed citation")
    h = heads["/publications/"]
    p.goto(BASE + "/publications/")
    p.wait_for_load_state("networkidle")
    text = flat(p.locator("main").text_content())
    year, first, last = h.one("citation_publication_date"), h.one("citation_firstpage"), h.one("citation_lastpage")
    check(None not in (year, first, last) and first.isdigit() and last.isdigit() and int(first) < int(last),
          f"/publications/: a year and a page range in the citation tags ({year}, {first} to {last})")
    check(f"({year}): {first}–{last}" in text, f"/publications/: they are the year and pages printed in the entry: ({year}): {first}–{last}")
    check(f"{h.one('citation_journal_title')} {h.one('citation_volume')}, no. {h.one('citation_issue')} ({year})" in text,
          "/publications/: journal, volume and issue are the printed ones")

    check(b.errors == [], f"no console errors: {b.errors}")
    check(b.bad_requests() == [], f"no failed loads: {b.bad_requests()}")
