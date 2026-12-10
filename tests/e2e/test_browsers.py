# The 長恨 edition in Safari's and Firefox's engines (Chromium is covered by the other scripts):
# no script errors, no sideways scroll on a phone, Old-Hangul clusters set as one syllable,
# and the three interactions a reader needs (version switch, search, page strip) working.
# Needs: tests/.venv/bin/python -m playwright install webkit firefox
import os
from playwright.sync_api import sync_playwright
from _lib import BASE, check

ROUTES = ["/janghan/", "/janghan/read/", "/janghan/read/jh01-004/", "/janghan/read/jh02-021/",
          "/janghan/read/doubt/", "/janghan/people/", "/janghan/places/", "/janghan/reception/",
          "/janghan/material/", "/janghan/essays/who-made-it/", "/janghan/method/"]
OUT = "tests/screenshots/browsers"
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as pw:
    for name in ("webkit", "firefox"):
        br = getattr(pw, name).launch()
        for w, h in [(375, 812), (1280, 900)]:
            opts = {"viewport": {"width": w, "height": h}}
            if w < 900 and name == "webkit":
                opts.update(is_mobile=True, has_touch=True, device_scale_factor=3)  # Firefox has no mobile emulation
            p = br.new_context(**opts).new_page()
            errs = []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append(m.text))
            for r in ROUTES:
                p.goto(BASE + r)
                p.wait_for_load_state("networkidle")
                sw, iw = p.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                check(sw <= iw, f"{name} {r} @ {w}px no horizontal overflow ({sw} <= {iw})")
                p.screenshot(path=f"{OUT}/{name}-{w}{r.strip('/').replace('/', '_') or 'home'}.png", full_page=False)
            check(not errs, f"{name} @ {w}px no script errors: {errs[:3]}")

            p.goto(BASE + "/janghan/read/jh01-004/")
            p.evaluate("document.fonts.load(\"400 18px 'JH Old Hangul'\", 'ᄯᅢ')")
            p.wait_for_function("[...document.fonts].some(f => f.family.includes('JH Old Hangul') && f.status === 'loaded')", timeout=8000)
            widths = p.evaluate("""(() => { const m = (t) => { const s = document.createElement('span'); s.style.cssText = 'font:400 40px var(--f-jh-han);position:absolute;white-space:nowrap'; s.textContent = t; document.querySelector('.jh').appendChild(s); const w = s.getBoundingClientRect().width; s.remove(); return w; }; return [m('ᄯᅢ'), m('때'), m('ᄭᅡ')]; })()""")
            check(abs(widths[0] - widths[1]) < 3 and abs(widths[2] - widths[1]) < 3, f"{name} @ {w}px old-Hangul clusters are one syllable ({widths})")

            p.goto(BASE + "/janghan/read/jh02-021/")
            p.locator(".jt-pick label", has_text="English").first.click()
            check(p.locator(".jt-e").first.is_visible() and not p.locator(".jt-o").first.is_visible(), f"{name} @ {w}px version switch (:has) works")

            p.goto(BASE + "/janghan/read/")
            p.locator("#q").focus()
            p.locator("#q").fill("문화뎍 시설")  # modern spacing; 1927 prints it solid
            p.wait_for_selector("#ledger .hit:not([hidden]) mark", timeout=8000)
            check(p.locator("#ledger li:visible").count() >= 1 and p.locator("#none").is_hidden(), f"{name} @ {w}px full-text search ignores spacing and marks the hit")
            check("q=" in p.url, f"{name} @ {w}px search kept in the address")
            p.goto(BASE + "/janghan/read/?q=%E9%87%91%E6%9C%88%E4%BB%99")
            p.wait_for_function("document.querySelectorAll('#ledger li:not([hidden])').length < 30", timeout=8000)
            check(p.locator("#q").input_value() == "金月仙", f"{name} @ {w}px search restored from the address")
        br.close()
