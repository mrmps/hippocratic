"""Exercise source links, filters, case anchors and rendered font coverage."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

rows = json.loads(Path("public/physicians.json").read_text())
base = sys.argv[1].rstrip("/") + "/physicians/"
out = Path(".cache/proof")
out.mkdir(exist_ok=True, parents=True)
with sync_playwright() as pw:
    for engine in [pw.chromium, pw.webkit]:
        b = engine.launch()
        for width in [1280, 390]:
            p = b.new_page(viewport={"width": width, "height": 900})
            errors = []
            p.on("pageerror", lambda err, errors=errors: errors.append(str(err)))
            assert p.goto(base).ok
            p.wait_for_load_state("networkidle")
            p.evaluate("document.fonts.ready")
            assert p.locator(".report").count() == len(rows)
            assert p.locator(".source").evaluate_all(
                'nodes=>nodes.map(n=>n.getAttribute("href"))'
            ) == [r["source"] for r in rows]
            assert p.evaluate("document.body.scrollWidth<=innerWidth")
            assert p.locator(".report").evaluate_all("ns=>ns.map(n=>n.id)") == [
                r["id"] for r in rows
            ]
            assert p.locator(".target.compact").first.evaluate(
                "e=>getComputedStyle(e).fontFamily.startsWith('Compact')"
            )
            assert p.locator(".target.inter").first.evaluate(
                "e=>getComputedStyle(e).fontFamily.startsWith('Inter')"
            )
            p.screenshot(path=out / f"{engine.name}-{width}-reports.png")
            clipped = p.locator(".target").evaluate_all(
                'ns=>ns.filter(n=>{const a=n.getBoundingClientRect(),b=n.closest(".scene").getBoundingClientRect();return a.left<b.left||a.right>b.right||a.top<b.top||a.bottom>b.bottom||n.scrollWidth>n.clientWidth+1}).map(n=>n.closest("section").id)'
            )
            assert not clipped, clipped
            expected = sum(1 if r["systemFont"] else 3 for r in rows if r["text"])
            assert p.locator(".target").count() == expected
            print(engine.name, width, expected, "renderings")
            p.locator("#oxygen").screenshot(
                path=out / f"{engine.name}-{width}-oxygen.png"
            )
            p.locator("#ct").screenshot(path=out / f"{engine.name}-{width}-ct.png")
            p.get_by_role("searchbox").fill("84%")
            assert p.locator(".report").count() == 1
            p.get_by_text("Reset", exact=True).click()
            p.get_by_role("combobox").select_option(label="Reported pair")
            assert p.locator(".report").count() == sum(
                r["category"] == "Reported pair" for r in rows
            )
            assert not errors, errors
            p.close()
        b.close()
