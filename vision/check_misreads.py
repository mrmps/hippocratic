"""Check the complete Next comparison using Playwright against the stored experiment."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path("dist/misreads")
report = json.loads(Path("artifacts/misreads/evaluate.json").read_text())
expected = len(report["rows"]) // 4
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    for width in (1480, 390):
        page = browser.new_page(viewport={"width": width, "height": 1000})
        failures = []
        page.on("pageerror", failures.append)
        page.goto("http://127.0.0.1:3417/misreads")
        page.wait_for_selector("tbody img")
        rows = page.locator(".comparison tbody tr")
        assert rows.count() == expected
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=root / f"review-{width}.png")
        rows.first.evaluate("e=>e.scrollIntoView({block:'start'})")
        page.screenshot(path=root / f"rows-{width}.png")
        if width > 400:
            values = page.locator(
                "td[data-pixels]"
            ).evaluate_all("""cells=>cells.map(c=>[
              c.dataset.pixels, [...c.querySelectorAll('code')].map(e=>e.textContent)])""")
            assert len(values) == expected * 4
            assert sorted(values) == sorted(
                [[r[7], [out or "(empty)" for out in r[8]]] for r in report["rows"]]
            )
            assert page.evaluate("""async()=>{const a=[...document.querySelectorAll('tbody img')];
            for(const i of a)i.loading='eager';await Promise.all(a.map(i=>i.decode()));return a.every(i=>i.naturalWidth===256 && i.naturalHeight===64)}""")
        page.get_by_placeholder("Search text, source or setting").fill("troponin")
        page.wait_for_function(
            "document.querySelectorAll('.comparison tbody tr').length===8"
        )
        assert rows.count() == 8
        assert not failures, failures
        page.close()
    browser.close()
print(
    expected, "rows, all pixels and responses matched at desktop, mobile search passed"
)
