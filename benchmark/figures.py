"""Capture the published examples and exercise the case library."""

import sys
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip("/") + "/"
out = Path("docs")
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1270, "height": 920}, device_scale_factor=1.5)
    p.on("pageerror", lambda e: print(e))
    p.set_default_timeout(12000)
    assert p.goto(base + "compact-study/").ok
    p.wait_for_selector("article")
    p.evaluate("document.fonts.ready")
    p.locator(".play").screenshot(path=out / "biopsy.png")
    for name, text in [("dose", "6 IU"), ("kit", "Kit 52I8"), ("batch", "Batch 34B7")]:
        p.goto(base + "compact-study/?q=" + quote(text) + "#cases")
        p.wait_for_function("document.querySelectorAll('article').length===4")
        item = p.locator("article").nth(1)
        item.scroll_into_view_if_needed()
        item.evaluate(
            'async a=>await Promise.all([...a.querySelectorAll("img")].map(i=>i.decode()))'
        )
        p.evaluate("document.fonts.ready")
        item.screenshot(path=out / (name + ".png"))
    for width in [1280, 390]:
        p.set_viewport_size({"width": width, "height": 900})
        assert p.goto(base + "library/").ok
        p.wait_for_selector(".pair")
        p.wait_for_load_state("networkidle")
        assert p.locator(".pair").count() == 195
        assert p.evaluate("document.body.scrollWidth<=innerWidth")
        p.get_by_role("checkbox").check()
        p.wait_for_function("document.querySelectorAll('.pair').length===16")
        p.screenshot(path=f".cache/library-{width}.png")
        p.get_by_role("button", name="Reset").click()
        p.get_by_role("searchbox").fill("6 IU")
        p.get_by_text("Compare the fonts", exact=True).first.click()
        p.wait_for_function("document.querySelectorAll('article').length===4")
    b.close()
