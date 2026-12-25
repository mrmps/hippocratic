"""Run against a local Next dev server or a root-hosted static export."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3421"
out = Path(".cache/proof")
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    for engine in [pw.chromium, pw.webkit]:
        browser = engine.launch()
        for route, face in [("/original/", "Research"), ("/compact-study/", "Compact")]:
            for width in [1280, 390]:
                p = browser.new_page(viewport={"width": width, "height": 920})
                errors = []
                p.on("pageerror", lambda err, errors=errors: errors.append(str(err)))
                assert p.goto(url + route).ok
                p.wait_for_selector("article")
                assert p.locator("article").count() == 640
                assert p.locator("article img").count() == 1920
                assert p.locator(".finding").is_visible()
                p.evaluate("document.fonts.ready")
                assert p.evaluate("document.body.scrollWidth<=innerWidth")
                assert face in p.locator(".specimens .hippocratic").evaluate(
                    "el=>getComputedStyle(el).fontFamily"
                )
                p.screenshot(path=out / f"{engine.name}-{face}-{width}.png")
                p.get_by_text("Meter", exact=True).first.click()
                assert p.locator(".specimens .inter").text_content() == "31.4  314"
                p.get_by_role("button", name="Bold", exact=True).click()
                p.locator("input[type=search]").fill("50.1 ML/HR")
                assert p.locator("article").count() == 4
                p.locator("article").first.scroll_into_view_if_needed()
                p.wait_for_function(
                    '[...document.querySelectorAll("article:first-of-type img")].every(i=>i.naturalWidth>0)'
                )
                p.screenshot(path=out / f"{engine.name}-{face}-{width}-table.png")
                p.get_by_role("button", name="Reset").click()
                p.locator("select").nth(2).select_option(label="Inter wins")
                assert 0 < p.locator("article").count() < 640
                assert not errors, errors
                print(engine.name, face, width, "passed", flush=True)
                p.close()
        browser.close()
