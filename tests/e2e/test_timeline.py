from _lib import Browser, BASE, check

with Browser() as b:
    p = b.page()
    p.goto(BASE + "/projects/buddhist-bridges/explore/")
    p.wait_for_load_state("networkidle")
    check(p.locator("#tl-chart svg").count() == 1 and not p.locator("#tl-chart-status").is_visible(), "timeline renders")
    p.locator("button.preset[data-preset='moved']").click()
    check(p.locator("button.preset[data-preset='moved']").get_attribute("aria-pressed") == "true", "preset pressed")
    p.locator(".zoombar button[data-zoom='B1']").click()
    check("marks shown" in p.locator("#tl-count").inner_text(), "count line")
    e = b.page()
    e.route("**/data/timeline.json", lambda r: r.abort())
    e.goto(BASE + "/projects/buddhist-bridges/explore/")
    e.wait_for_timeout(800)
    check(e.locator("#tl-chart-status").is_visible() and "could not be loaded" in e.locator("#tl-chart-status").inner_text(), "error state")
    e.unroute("**/data/timeline.json")
    e.locator("#tl-retry").click()
    e.wait_for_selector("#tl-chart svg", timeout=5000)
    check(e.locator("#tl-chart svg").count() == 1, "retry renders")
    check(all(("timeline.json" in x) or ("ERR_FAILED" in x) for x in b.errors) and len(b.errors) <= 1, f"only the aborted fetch may log: {b.errors}")

# ——— presets and zoom: drawn at 40px, a 44px press area under a finger, no two areas meeting ———
# The drawn size is DESIGN.md row 70. The press area is measured by asking the page which element
# is under a point just above and just below the pill.
PRESS = """(sel) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).map((e) => {
  e.scrollIntoView({block: 'center', behavior: 'instant'});  // the page scrolls smoothly by default; the measurement needs the element in place now
  const r = e.getBoundingClientRect(), cx = r.left + r.width / 2;
  const on = (y) => { const h = document.elementFromPoint(cx, y); return h === e || (!!h && e.contains(h)); };
  let up = 0, down = 0;
  while (up < 12 && on(r.top - up - 0.5)) up++;
  while (down < 12 && on(r.bottom + down + 0.5)) down++;
  return {text: e.textContent.trim(), drawn: r.height, press: r.height + up + down};
})"""
# The press box of a control: its own box and, where it has one, the box of its ::after. Pairs that overlap.
MEET = """([sel, others]) => {
  const px = (v) => parseFloat(v) || 0;
  const box = (e) => {
    const r = e.getBoundingClientRect(), c = getComputedStyle(e, '::after'), s = getComputedStyle(e);
    let [t, b, l, rt] = [r.top, r.bottom, r.left, r.right];
    if (c.content !== 'none' && c.position === 'absolute') {
      t = Math.min(t, r.top + px(s.borderTopWidth) + px(c.top)); b = Math.max(b, r.bottom - px(s.borderBottomWidth) - px(c.bottom));
      l = Math.min(l, r.left + px(s.borderLeftWidth) + px(c.left)); rt = Math.max(rt, r.right - px(s.borderRightWidth) - px(c.right));
    }
    return {e, name: (e.textContent.trim() || e.tagName).slice(0, 30), t: t + scrollY, b: b + scrollY, l, r: rt};
  };
  const seen = (e) => e.getClientRects().length > 0;
  const mine = [...document.querySelectorAll(sel)].filter(seen).map(box);
  const all = [...new Set([...document.querySelectorAll(sel), ...document.querySelectorAll(others)])].filter(seen).map(box);
  const out = [];
  for (const a of mine) for (const o of all) {
    if (a.e === o.e || a.e.contains(o.e) || o.e.contains(a.e)) continue;
    const x = Math.min(a.r, o.r) - Math.max(a.l, o.l), y = Math.min(a.b, o.b) - Math.max(a.t, o.t);
    if (x > 0.01 && y > 0.01 && !out.some((p) => p[0] === o.name && p[1] === a.name)) out.push([a.name, o.name, +x.toFixed(2), +y.toFixed(2)]);
  }
  return out;
}"""
TOGGLES = "#timeline .tl-controls .preset, #timeline .zoombar button"
NEAR = "#timeline button, #timeline summary, #timeline label, #timeline a[href], #timeline .fk-plot"

with Browser() as b:
    m = b.page()
    m.goto(BASE + "/projects/buddhist-bridges/explore/")
    m.wait_for_load_state("networkidle")
    press = m.evaluate(PRESS, TOGGLES)
    check(len(press) == 8 and all(abs(x["drawn"] - 40) < 0.6 and x["press"] < 42 for x in press),
          f"with a mouse the four presets and four zoom buttons are 40px, drawn and pressed: {[(x['drawn'], x['press']) for x in press]}")
    for w in (320, 390):
        ctx = b.browser.new_context(viewport={"width": w, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
        t = ctx.new_page()
        t.goto(BASE + "/projects/buddhist-bridges/explore/")
        t.wait_for_load_state("networkidle")
        check(t.evaluate("matchMedia('(pointer: coarse)').matches"), f"{w}: the page sees a coarse pointer")
        press = t.evaluate(PRESS, TOGGLES)
        check(len(press) == 8 and all(abs(x["drawn"] - 40) < 0.6 for x in press), f"{w}: presets and zoom are still drawn at 40px: {[x['drawn'] for x in press]}")
        small = [(x["text"], x["press"]) for x in press if x["press"] < 44]
        check(small == [], f"{w}: each takes a press area of at least 44px: {small}")
        t.evaluate("document.querySelector('#timeline details.adv').open = true")
        meet = t.evaluate(MEET, [TOGGLES, NEAR])
        check(meet == [], f"{w}: no press area meets another control: {meet}")
        check(t.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{w}: no sideways scroll")
        t.locator("button.preset[data-preset='moved']").tap()
        check(t.locator("button.preset[data-preset='moved']").get_attribute("aria-pressed") == "true", f"{w}: a tap still presses a preset")
        ctx.close()
    check(b.errors == [], f"no console errors: {b.errors}")
