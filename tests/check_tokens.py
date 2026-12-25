"""Tokens-only gate. Usage: tests/check_tokens.py [SRC_DIR] [--report]   (default SRC_DIR: src/)

The project rule (CLAUDE.md, "Tokens only"): src/styles/tokens.css is the only file that declares a colour or
a font family. This script fails (exit 1) when any other .astro, .css, .ts, .js, .mjs or .svg file under src/
holds:
  a hex colour (#abc, #abcd, #aabbcc, #aabbccdd), wherever it stands: rule, style attribute, SVG attribute, script
  a colour function: rgb() rgba() hsl() hsla() hwb() lab() lch() oklab() oklch() color()
  color-mix() with anything but var(--token), transparent or currentColor as its colours
  a named colour (red, white, rebeccapurple ...) as the value of a colour property, a custom property, an SVG
    colour attribute (fill, stroke, stop-color ...) or a colour set from script (setAttribute, el.style)
  a font family: font-family or the font shorthand whose family is not var(--token); an SVG font-family
    attribute; fontFamily or canvas .font set from script; an @font-face block
  a theme-color meta whose value differs from --ground in tokens.css (the one literal HTML needs)
Allowed: var(--token), transparent, currentColor, none, inherit, the `@supports (color: color-mix(...))`
feature probe, url(#pattern) references, and #fragment links.
Not checked: system colours (CanvasText ...), data files (.json), and whether a var(--name) is declared
anywhere. Comments are skipped. The stylesheets under public/ are outside the rule's scan (the map's
standalone sheet is a recorded exception).

--report also counts, without failing, what the rule's other half would cover (font sizes in px, literal
radius, literal px in margin, padding and gap). Those are the owner's to settle, so they are not a gate."""
import collections, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
REPORT = "--report" in sys.argv
SRC = (Path(args[0]) if args else ROOT / "src").resolve()
TOKENS = SRC / "styles" / "tokens.css"
if not TOKENS.is_file():
    sys.exit(f"FAIL: no token file at {TOKENS}")
SUFFIXES = {".astro", ".css", ".ts", ".js", ".mjs", ".svg"}
# An element id that happens to spell a hex colour (for example #add or #facade) is listed here, with the file
# that uses it, so the hex rule can tell it from a colour. Empty on 25 Dec 2026.
HEX_LIKE_IDS = set()

NAMED = set("""aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown
burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod
darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon
darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey
dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey
honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral
lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue
lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine
mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise
mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered
orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple
rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue
slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white
whitesmoke yellow yellowgreen""".split())

COLOUR_PROP = (r"--[\w-]+|color|background(?:-color|-image)?|border(?:-(?:top|right|bottom|left|block|inline|block-start"
               r"|block-end|inline-start|inline-end))?(?:-color)?|outline(?:-color)?|fill|stroke|box-shadow|text-shadow"
               r"|text-decoration(?:-color)?|caret-color|accent-color|stop-color|flood-color|lighting-color"
               r"|column-rule(?:-color)?|scrollbar-color|-webkit-text-fill-color|-webkit-text-stroke(?:-color)?"
               r"|-webkit-tap-highlight-color|text-emphasis(?:-color)?")
HEX = re.compile(r"(?<![&\w])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])")
HEX_NOT_COLOUR = re.compile(r"(?:href\s*=\s*[\"'{`]*|url\(\s*[\"']?)$")
FUNC = re.compile(r"(?<![\w-])(rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(")
MIX = re.compile(r"(?<![\w-])color-mix\(")
MIX_WORDS = {"in", "srgb", "srgb-linear", "display-p3", "a98-rgb", "prophoto-rgb", "rec2020", "lab", "oklab", "xyz",
             "xyz-d50", "xyz-d65", "hsl", "hwb", "lch", "oklch", "shorter", "longer", "increasing", "decreasing",
             "hue", "transparent", "currentcolor"}
DECL = re.compile(rf"(?<![\w-])({COLOUR_PROP})\s*:\s*([^;{{}}<>]*)")
ATTR = re.compile(r"(?<![\w-])(fill|stroke|stop-color|flood-color|lighting-color|color|bgcolor)\s*=\s*"
                  r"(\"[^\"]*\"|'[^']*'|\{[^}]*\})")
SCRIPT_SET = re.compile(r"(?:setAttribute\(\s*['\"](?:fill|stroke|color|stop-color)['\"]\s*,|"
                        r"\.style\.(?:color|background|backgroundColor|borderColor|outlineColor|fill|stroke)\s*=)"
                        r"([^;\n]*)")
WORD = re.compile(r"(?<![\w.#$-])([A-Za-z]+)(?![\w(-])")
FAMILY = re.compile(r"(?<![\w-])font-family\s*:\s*([^;{}\n]*)")
FAMILY_ATTR = re.compile(r"(?<![\w-])font-family\s*=\s*(\"[^\"]*\"|'[^']*'|\{[^}]*\})")
SHORTHAND = re.compile(r"(?<![\w-])font\s*:\s*([^;{}\n]*)")
SCRIPT_FONT = re.compile(r"(?:fontFamily\s*[:=]|\.font\s*=|setProperty\(\s*['\"]font(?:-family)?['\"]\s*,)([^;\n]*)")
FONT_FACE = re.compile(r"@font-face\b")
KEYWORD = r"(?:inherit|initial|unset|revert)"
VAR = r"var\(\s*--[\w-]+\s*\)"
THEME = re.compile(r"<meta\s+name=[\"']theme-color[\"']\s+content=[\"']([^\"']*)[\"']")


def blank(m):
    """Replace a match by spaces, keeping its line breaks, so line numbers stay true."""
    return re.sub(r"[^\n]", " ", m.group(0))


def strip_comments(t):
    t = re.sub(r"/\*.*?\*/", blank, t, flags=re.S)
    t = re.sub(r"<!--.*?-->", blank, t, flags=re.S)
    t = re.sub(r"(?m)(?:^|(?<=\s))//[^\n]*", blank, t)  # a // comment, not the // of an address
    return re.sub(r"@supports\s*\([^{]*\)\s*(?=\{)", blank, t)  # a feature probe declares nothing


def balanced(t, i):
    """Text inside the parenthesis that opens at t[i - 1]."""
    depth, j = 1, i
    while j < len(t) and depth:
        depth += {"(": 1, ")": -1}.get(t[j], 0); j += 1
    return t[i:j - 1]


def clean(v):
    return re.sub(r"\s*!important\s*$", "", v.strip().strip("\"'`").strip())


ground = re.search(r"--ground\s*:\s*(#[0-9a-fA-F]{3,8})", TOKENS.read_text())
bad = collections.defaultdict(list)
counts = {"font size in px": collections.Counter(), "literal radius": collections.Counter(),
          "literal px in margin, padding or gap": collections.Counter()}
files = [f for f in sorted(SRC.rglob("*")) if f.suffix in SUFFIXES and f != TOKENS]
for f in files:
    raw = f.read_text(encoding="utf-8", errors="replace")
    t = strip_comments(raw)
    rel = f.relative_to(SRC.parent).as_posix()
    at = lambda m: f"{rel}:{t.count(chr(10), 0, m.start()) + 1}: {' '.join(m.group(0).split())[:90]}"

    theme = [m.span(1) for m in THEME.finditer(t)]
    for m in THEME.finditer(t):
        if not ground or m.group(1).lower() != ground.group(1).lower():
            bad["theme-color that is not --ground"].append(at(m))
    for m in HEX.finditer(t):
        if any(a <= m.start() < b for a, b in theme) or HEX_NOT_COLOUR.search(t[max(0, m.start() - 16):m.start()]):
            continue
        if m.group(0) in HEX_LIKE_IDS: continue
        bad["hex colour"].append(at(m))
    for m in FUNC.finditer(t):
        bad["colour function"].append(at(m))
    for m in MIX.finditer(t):
        inner = re.sub(r"var\(\s*--[\w-]+\s*\)", " ", balanced(t, m.end()))
        left = [w for w in re.findall(r"[A-Za-z][\w-]*", inner) if w.lower() not in MIX_WORDS]
        if left or "#" in inner or "(" in inner:
            bad["color-mix() with a literal colour"].append(at(m))
    for rx, grp in ((DECL, 2), (ATTR, 2), (SCRIPT_SET, 1)):
        for m in rx.finditer(t):
            hit = [w for w in WORD.findall(m.group(grp)) if w.lower() in NAMED]
            if hit: bad["named colour"].append(f"{at(m)}  [{', '.join(sorted(set(hit)))}]")
    for m in FAMILY.finditer(t):
        if not re.fullmatch(rf"{VAR}|{KEYWORD}", clean(m.group(1))): bad["font family"].append(at(m))
    for m in FAMILY_ATTR.finditer(t):
        if not re.fullmatch(VAR, clean(m.group(1))): bad["font family"].append(at(m))
    for m in SHORTHAND.finditer(t):
        v = clean(m.group(1))
        outside = v  # what is left outside parentheses, however deep they nest
        while re.search(r"\([^()]*\)", outside): outside = re.sub(r"\([^()]*\)", "", outside)
        if not (re.fullmatch(KEYWORD, v) or (re.search(rf"{VAR}$", v) and "," not in outside)):
            bad["font family"].append(at(m))
    for m in SCRIPT_FONT.finditer(t):
        if "var(--" not in m.group(1): bad["font family"].append(at(m))
    for m in FONT_FACE.finditer(t):
        bad["font family"].append(at(m))

    if REPORT:
        for m in re.finditer(r"(?<![\w-])font-size\s*:\s*([^;{}\n]*)", t):
            if re.search(r"\d(?:\.\d+)?px", m.group(1)) and "var(" not in m.group(1): counts["font size in px"][rel] += 1
        for m in SHORTHAND.finditer(t):
            if re.search(r"(?<![\w-])\d+(?:\.\d+)?px", m.group(1).split("var(")[0]): counts["font size in px"][rel] += 1
        for m in re.finditer(r"(?<![\w-])border(?:-[a-z]+){0,2}-radius\s*:\s*([^;{}\n]*)", t):
            if "var(" not in m.group(1) and re.search(r"\d", m.group(1)): counts["literal radius"][rel] += 1
        for m in re.finditer(r"(?<![\w-])(?:margin|padding|gap|row-gap|column-gap)(?:-[a-z-]+)?\s*:\s*([^;{}\n]*)", t):
            if re.search(r"\dpx", m.group(1)) and "var(" not in m.group(1):
                counts["literal px in margin, padding or gap"][rel] += 1

REPAIR = {
    "hex colour": "use var(--token). If the colour is new, add the token to src/styles/tokens.css with a DESIGN.md row. If this is an element id that spells a hex colour, add it to HEX_LIKE_IDS in tests/check_tokens.py.",
    "colour function": "use var(--token); a tint goes into tokens.css as its own token, or is mixed with color-mix() from two tokens.",
    "color-mix() with a literal colour": "mix tokens only: color-mix(in srgb, var(--a) 60%, var(--b)).",
    "named colour": "use var(--token) (for white: var(--white)); transparent, currentColor and none are allowed.",
    "font family": "name the family through a token: font-family: var(--f-ui), or end the font shorthand with var(--f-...). Families and @font-face live in tokens.css and the fontsource imports only.",
    "theme-color that is not --ground": "the theme-color meta in src/layouts/Base.astro must equal --ground in tokens.css: change both together.",
}
if REPORT:
    for name, c in counts.items():
        print(f"count (no gate): {name}: {sum(c.values())} in {len(c)} files")
        for rel, n in c.most_common(): print(f"    {n:4}  {rel}")
for name, lines in bad.items():
    print(f"FAIL: {name} outside src/styles/tokens.css: {len(lines)}")
    for line in lines[:30]: print(f"    {line}")
    if len(lines) > 30: print(f"    … and {len(lines) - 30} more")
    print(f"    repair: {REPAIR[name]}")
if bad:
    sys.exit(1)
print(f"tokens only: {len(files)} files under {SRC.name}/ hold no colour and no font family of their own "
      f"(theme-color equals --ground {ground.group(1) if ground else '?'})")
