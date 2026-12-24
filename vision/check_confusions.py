"""Exercise the full local report and preserve both viewports."""

import json

from confusions import OUT
from playwright.sync_api import sync_playwright

data = json.loads((OUT / "results.json").read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in [1200, 390]:
        page = browser.new_page(viewport={"width": width, "height": 950})
        assert page.goto("http://127.0.0.1:3417/confusions.html").ok
        assert page.locator("article").count() == len(data["cases"])
        assert page.locator("img").count() == len(data["rows"])
        assert page.evaluate(
            "document.body.scrollWidth <= innerWidth && [...document.images].every(i=>i.naturalWidth>0)"
        )
        assert page.locator("code.swap").count() == sum(
            r.get("swap", 0) for r in data["counts"].values()
        )
        page.screenshot(path=OUT / f"{width}.png")
        page.locator("select").select_option("repeat")
        assert page.locator("article:visible").count() == sum(
            r["repeat"] for r in data["cases"]
        )
        page.locator("input").fill("biopsy")
        assert page.locator("article:visible").count() == 1
        page.close()
    browser.close()
