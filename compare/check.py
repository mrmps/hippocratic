"""Drive the comparison UI in real browsers, including links to failures."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

if len(sys.argv) > 1:
    url = sys.argv[1]
else:
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="dist/explorer")
    )
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
output = Path("dist")
output.mkdir(exist_ok=True)
with sync_playwright() as pw:
    for engine, width in [("chromium", 1360), ("webkit", 390), ("firefox", 1024)]:
        b = getattr(pw, engine).launch()
        page = b.new_page(viewport={"width": width, "height": 1040})
        errors = []
        page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
        page.goto(url)
        page.wait_for_selector("article")
        page.evaluate("document.fonts.ready")
        assert page.locator("article").count() == len(json.loads(Path("maude/results.json").read_text())["cases"])
        for row in page.locator("article").all():
            samples = row.locator(".sample span:not(.mobile)").all_text_contents()
            assert len(samples) == 6 and samples[:2] == samples[2:4] == samples[4:]
        first = page.locator(".sample span:not(.mobile)").first
        assert first.inner_text() == "1.7 MMOL/L"
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        page.screenshot(path=output / f"gallery-{engine}.png")
        page.select_option("#scope", "quoted")
        assert page.locator("article").count() == 6
        page.fill("#find", "MG/DAY")
        assert page.locator("article").count() == 1
        page.click("#bold")
        page.select_option("#points", "16")
        assert page.locator(".sample").last.evaluate(
            "el => getComputedStyle(el).fontWeight + getComputedStyle(el).fontSize"
        ) == "70016px"
        page.click("#lab")
        page.wait_for_selector("#primary canvas")
        page.screenshot(path=output / f"comparison-{engine}.png")
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        n = page.locator("#cases button").count()
        assert n == len(json.loads(Path("maude/results.json").read_text())["cases"])
        page.click("#allfonts")
        assert page.locator(".card").count() == page.locator("#base option").count() + 1
        page.click("#failure")
        assert page.locator(".card").nth(1).locator("strong").inner_text() in [
            "One blank",
            "Both blank",
            "Identical",
        ]
        page.click("#win")
        page.select_option("#base", label="Geist")
        page.wait_for_selector("#primary canvas")
        assert page.locator(".card h2").first.inner_text() == "Geist"
        page.select_option("#weight", label="Bold")
        page.select_option("#size", label="16 px")
        page.select_option("#cut", label="144")
        page.click("#normal")
        page.reload()
        page.wait_for_selector("#primary canvas")
        assert page.locator(".card h2").first.inner_text() == "Geist"
        page.select_option("#filter", "clear")
        page.wait_for_selector("#primary canvas")
        assert "metoprolol" in page.locator("#primary canvas").first.get_attribute(
            "aria-label"
        )
        page.select_option("#group", "reading")
        page.select_option("#filter", "all")
        page.wait_for_selector("#primary canvas")
        assert page.locator("#cases button").count() > 0
        page.select_option("#base", label="Liberation Sans")
        page.select_option("#filter", "ten")
        assert not page.locator("#primary canvas").count()
        page.select_option("#filter", "all")
        page.select_option("#group", "synthetic")
        page.wait_for_selector("#primary canvas")
        assert page.locator("#cases button").count() == len(
            json.loads(Path("maude/probes.json").read_text())
        )
        page.select_option("#group", "source")
        page.fill("#query", "1544104")
        page.wait_for_selector("#primary canvas")
        assert page.locator("#cases button").count() == 1
        page.click("#ranking")
        assert page.locator("table tr").count() > 3
        assert not errors, errors
        print(engine, n, "passed", flush=True)
        b.close()
