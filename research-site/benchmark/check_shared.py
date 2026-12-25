"""Verify the combined comparison, model labels, crops, filters and request budget."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip("/") + "/"
path = Path(sys.argv[2] if len(sys.argv) > 2 else "public/shared.json")
data = json.loads(path.read_text())
rows = data["rows"]
by_seed = {(str(r["seed"]), str(r["size"])): r for r in rows}
assert len(rows) == len(by_seed)
fresh = [r for r in rows if r["kind"] == "fresh"]
holdout = [r for r in rows if r["kind"] == "holdout"]
assert len(fresh) == len(holdout) == 2048
assert "lead" in {f["id"] for f in data["fonts"]}
models = ("small", "large")
out = Path(".cache/proof")
out.mkdir(parents=True, exist_ok=True)


def choose(page, label, option):
    page.get_by_role("combobox", name=label, exact=True).click()
    page.get_by_role("option", name=option, exact=True).click()


def check_window(page):
    visible = page.locator(".compare-case").evaluate_all(
        """ns=>ns.map(n=>[n.dataset.seed,n.dataset.size,Array.from(n.querySelectorAll('td'),td=>[td.dataset.font,td.querySelector("img").src,...Array.from(td.querySelectorAll('code'),x=>x.textContent)])])"""
    )
    assert visible
    for seed, size, cells in visible:
        r = by_seed[seed, size]
        for font, src, small, large in cells:
            field = r["results"][font]
            assert (small, large) == tuple(field[m] or "∅" for m in models)
            assert src == data["images"][field["crop"]]


def exercise(browser, engine, width):
    p = browser.new_page(viewport={"width": width, "height": 940})
    if len(sys.argv) > 2:
        p.route("**/shared.json", lambda route: route.fulfill(json=data))
    errors = []
    requests = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("request", lambda r: requests.append(r.url))
    assert p.goto(base).ok
    p.wait_for_selector(".compare-case")
    p.wait_for_load_state("networkidle")
    p.evaluate("document.fonts.ready")
    assert p.evaluate("document.body.scrollWidth<=innerWidth")
    assert int(p.get_by_role("table").get_attribute("aria-rowcount")) == len(rows) + 1
    check_window(p)
    for f in data["fonts"]:
        font = f["id"]
        n = sum(r["results"][font][m] == r["text"] for r in holdout for m in models)
        assert (
            f"{n}/{2 * len(holdout)}"
            in p.locator(f'thead [data-font="{font}"]').inner_text()
        )
        if f["url"]:
            assert p.evaluate(
                "font=>Array.from(document.fonts).some(f=>f.family===font&&f.status==='loaded')",
                "Study-" + font,
            )
    p.screenshot(path=out / f"{engine}-{width}-shared.png")
    sc = p.locator(".compare-scroll")
    sc.evaluate(
        "e=>{e.scrollIntoView();e.scrollTop=e.scrollHeight;e.scrollLeft=e.scrollWidth}"
    )
    p.locator(f'[aria-rowindex="{len(rows) + 1}"]').wait_for(state="attached")
    check_window(p)
    assert sc.evaluate(
        """e=>{const a=e.getBoundingClientRect();const b=e.querySelector('thead th').getBoundingClientRect();return Math.abs(a.left-b.left)<3&&Math.abs(a.top-b.top)<3}"""
    )
    p.screenshot(path=out / f"{engine}-{width}-last.png")
    p.get_by_role("button", name="Back to filters").click()
    assert p.locator('a[href$="numeric-audit.csv"]').count() == 1
    choose(p, "Cases", "First panel")
    assert p.locator(".compare-key b").inner_text() == f"{len(fresh):,} views"
    assert (
        p.locator(".compare-case [scope=row]")
        .first.inner_text()
        .startswith("First panel")
    )
    choose(p, "Cases", "Confirmation")
    assert (
        p.locator(".compare-case [scope=row]")
        .first.inner_text()
        .startswith("Confirmation")
    )
    choose(p, "Compare with Compact", "Lead")
    check_window(p)
    assert p.locator(".compare-case").first.locator('td[data-font="lead"]').count() == 1
    choose(p, "Compare with Compact", "Decimal")
    choose(p, "Outcome", "Losses vs Compact")
    count = sum(
        any(
            r["results"]["decimal"][m] != r["text"] == r["results"]["compact"][m]
            for m in models
        )
        for r in holdout
    )
    assert p.locator(".compare-key b").inner_text() == f"{count:,} views"
    if count:
        check_window(p)
    p.get_by_role("button", name="Reset", exact=True).click()
    assert int(p.get_by_role("table").get_attribute("aria-rowcount")) == len(rows) + 1
    assert not [u for u in requests if u.endswith(".png")]
    assert not errors, errors
    print(
        engine,
        width,
        len(rows),
        "views,",
        len(requests),
        "requests,",
        count,
        "confirmation Decimal losses by row",
    )
    p.close()


with sync_playwright() as pw:
    for engine in [pw.chromium, pw.webkit]:
        b = engine.launch()
        for width in [1440, 390]:
            exercise(b, engine.name, width)
        b.close()
