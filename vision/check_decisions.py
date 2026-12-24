"""Check frozen results against the rendered decision table on desktop and mobile."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path("dist/pair")
data = json.loads(Path("web/public/decisions/decisions.json").read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for width in (1480, 390):
        page = browser.new_page(viewport={"width": width, "height": 1040})
        page.set_default_timeout(120000)
        failures = []
        page.on("pageerror", failures.append)
        page.goto("http://127.0.0.1:3417/decisions")
        table = page.locator(".comparison")
        table.locator("tr").first.wait_for(state="attached")
        rows = table.locator("tbody tr")
        assert rows.count() == len(data["groups"])
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=out / f"decisions-{width}.png")
        rows.first.evaluate("r=>r.scrollIntoView({block:'start'})")
        page.screenshot(path=out / f"pairs-{width}.png")
        if width > 400:
            urls = table.locator(
                "td > img"
            ).evaluate_all("""async imgs=>{
            for(const i of imgs)i.loading='eager'
            await Promise.all(imgs.map(i=>i.decode()))
            return imgs.map(i=>[i.getAttribute('src').split('/').pop(),i.naturalWidth,i.naturalHeight])}""")
            assert urls == [
                [g[f]["image"], 256, 64]
                for g in data["groups"]
                for f in ["Inter", "Nova", "Trial", "Arial"]
            ]
        for model, label in [
            ("cnn", "Trained reader"),
            ("qwen", "Qwen 0.8B"),
            ("logit", "Template check"),
        ]:
            page.get_by_role("button", name=label, exact=True).click()
            page.get_by_role("button", name="D01 losses").click()
            assert rows.count() == data["summary"]["paired"][model]["losses"]
        page.get_by_role("button", name="Incident pairs").click()
        assert rows.count() == 24
        page.get_by_placeholder("Find either value").fill("<75.000")
        assert rows.count() == 8
        assert not failures, failures
        page.close()
    browser.close()
print(len(data["groups"]), "matched rows, all PNGs and filters verified")
