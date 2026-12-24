"""Exercise source links, filters, case anchors and rendered font coverage."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

collection = sys.argv[2] if len(sys.argv) > 2 else "physicians"
rows = json.loads(Path(f"public/{collection}.json").read_text())
base = sys.argv[1].rstrip("/") + f"/{collection}/"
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
            p.screenshot(path=out / f"{engine.name}-{width}-{collection}.png")
            clipped = p.locator(".target").evaluate_all(
                'ns=>ns.filter(n=>{const a=n.getBoundingClientRect(),b=n.closest(".scene").getBoundingClientRect();return a.left<b.left||a.right>b.right||a.top<b.top||a.bottom>b.bottom||n.scrollWidth>n.clientWidth+1}).map(n=>n.closest("section").id)'
            )
            assert not clipped, clipped
            expected = sum(1 if r["systemFont"] else 3 for r in rows if r["text"])
            assert p.locator(".target").count() == expected
            print(engine.name, width, expected, "renderings")
            if collection == "readings":
                data = json.loads(Path("public/reads.json").read_text())
                for j in range(6):
                    p.get_by_label("Rendering size").select_option(str(j))
                    expected_reads = []
                    for r in rows:
                        view = data[r["id"]]["views"][j]
                        for font in (
                            "hippocratic",
                            "inter",
                            "arial",
                            "candidate",
                            "fallback",
                        ):
                            if font in view:
                                expected_reads.append(
                                    [
                                        view[font]["image"],
                                        view[font]["small"] or "∅",
                                        view[font]["large"] or "∅",
                                    ]
                                )
                    actual = p.locator(".extraction").evaluate_all(
                        """ns=>ns.map(n=>[n.querySelector('img').src.split('/').pop(),...Array.from(n.querySelectorAll('code'),c=>c.textContent)])"""
                    )
                    assert actual == expected_reads, j
                    assert p.evaluate("document.body.scrollWidth<=innerWidth")
                p.locator("#alert").scroll_into_view_if_needed()
                p.locator("#alert img").evaluate_all(
                    "imgs=>Promise.all(imgs.map(i=>i.decode()))"
                )
                p.locator("#alert").screenshot(
                    path=out / f"{engine.name}-{width}-meter.png"
                )
                p.get_by_label("Machine result").select_option("regression")
                assert p.locator("#mass").count() == 1
                p.get_by_text("Reset", exact=True).click()
                assert p.locator(".contrast").evaluate_all(
                    "ns=>ns.map(n=>Array.from(n.querySelectorAll('strong'),s=>s.textContent))"
                ) == [[r["text"], r["misread"]] for r in rows]
                assert p.locator("#line-break mark").all_text_contents() == ["L"] * 3
                p.locator("#line-break").screenshot(
                    path=out / f"{engine.name}-{width}-break.png"
                )
                p.get_by_role("combobox", name="Profession").select_option(
                    label="Pharmacy"
                )
                p.get_by_role("combobox", name="Evidence").select_option(
                    label="Reported pair"
                )
                p.get_by_role("checkbox").check()
                assert p.locator(".report").count() == sum(
                    r["team"] == "Pharmacy"
                    and r["category"] == "Reported pair"
                    and not r["previous"]
                    for r in rows
                )
                p.get_by_role("searchbox").fill("TRENTAL")
                assert p.locator(".report").count() == 1
                p.get_by_text("Reset", exact=True).click()
                assert p.locator(".report").count() == len(rows)
            else:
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
