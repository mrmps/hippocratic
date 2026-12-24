"""Verify the offline confirmation table against every exported model reading."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

out = Path("dist/confirmation-check")
out.mkdir(exist_ok=True)
with (
    TemporaryDirectory() as tmp,
    ZipFile("artifacts/interlab/Hippocratic-100-strings.zip") as kit,
    sync_playwright() as pw,
):
    kit.extractall(tmp)
    report = json.loads(kit.read("unseen.json"))
    missed = sum(
        m["overall"]["readings"] - m["overall"]["exact"] for m in report.values()
    )
    browser = pw.chromium.launch()
    page = browser.new_page(offline=True)
    page.goto((Path(tmp) / "index.html").as_uri())
    assert page.locator("article").count() == 400
    assert page.locator(".reading").count() == 800 * len(report)
    assert page.locator(".miss").count() == missed
    assert page.evaluate(
        """()=>Array.from(document.images).every(img=>img.complete&&img.naturalWidth>0)"""
    )
    assert page.evaluate("""()=>Array.from(document.querySelectorAll("article")).every(a=>
        Array.from(a.querySelectorAll(".reading")).every(cell=>
        cell.classList.contains("miss")===(a.querySelector("h2 code").textContent!==cell.querySelector("code").textContent)))""")
    for width in (390, 1360):
        page.set_viewport_size({"width": width, "height": 1000})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=out / f"comparison-{width}.png")
    print(page.locator("img").count(), "images loaded,", missed, "misses")
    browser.close()
