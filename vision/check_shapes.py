"""Exercise both frozen reports on the running Next server and save layout evidence."""

from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    for trial, folder in [("g01", "shape"), ("g02", "shape2")]:
        page = browser.new_page()
        for view, width in [("desktop", 1150), ("phone", 390)]:
            page.set_viewport_size({"width": width, "height": 880})
            assert page.goto("http://127.0.0.1:3417/" + trial + ".html").ok
            assert page.locator("article").count() == 1048
            assert page.locator("img").count() == 5752
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            page.locator("#group").select_option("anchor")
            visible = page.locator("article:visible")
            assert visible.count() == 24
            page.locator("#issue").select_option("flip")
            assert 0 < visible.count() < 24
            page.locator("#group").select_option("synthetic")
            for issue in ("gain", "loss"):
                page.locator("#issue").select_option(issue)
                assert 0 < visible.count() < 1024
            page.locator("#issue").select_option("")
            page.locator("#group").select_option("fraction")
            assert visible.count() == 256
            page.locator("nav").evaluate("e=>e.scrollIntoView()")
            visible.first.locator("img").last.evaluate("i=>i.decode()")
            page.screenshot(path=Path("artifacts") / folder / (view + ".png"))
        page.close()
    browser.close()
