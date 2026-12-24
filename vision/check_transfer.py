"""Replay the rendered review on the project's running Next server."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for folder, label in [("transfer", "g03"), ("transfer4", "g04")]:
        out = Path("artifacts") / folder
        rows = json.loads((out / "reads.json").read_text())
        page = browser.new_page()
        for width in [1200, 390]:
            page.set_viewport_size({"width": width, "height": 970})
            assert page.goto("http://127.0.0.1:3417/" + label + ".html").ok
            assert page.locator("article").count() * 4 == len(rows)
            assert page.locator("figure img").count() == len(rows)
            assert page.evaluate(
                "document.body.scrollWidth<=innerWidth && [...document.images].every(i=>i.naturalWidth>0)"
            )
            page.screenshot(path=out / f"{width}.png")
            page.locator("select").first.select_option("cases")
            page.locator("input").fill("50.1" if label == "g03" else "31.4")
            assert page.locator("article:visible").count() == 8
            page.locator("input").fill("")
            page.locator("select").first.select_option("")
            for outcome in ["loss", "win", "swap"]:
                page.locator("select").last.select_option(outcome)
                assert (
                    page.locator("article:visible").count()
                    == page.locator(f'article[data-flags~="{outcome}"]').count()
                )
        page.close()
    browser.close()
