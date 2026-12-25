"""Check published table against the per-crop model records and save review images."""

import base64
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

data = json.loads(Path("public/decimals.json").read_text())
rows = data["trials"]
assert len(rows) == 654 and len({(r["seed"], r["size"]) for r in rows}) == 654
fonts = ["candidate", "compact", "inter", "arial"]
records = (
    [r[f] for r in rows for f in fonts + ["pair", "inset"] if f in r]
    + data["gap"]
    + data["fixed"]
)
seen = {}
for d in records:
    key = d["crop"]
    im = Image.open(Path("public/decimal") / (key + ".png"))
    assert hashlib.sha256(im.tobytes() + str(im.size).encode()).hexdigest()[:24] == key
    answers = [d[m] for m in ["small", "large"]]
    assert seen.setdefault(key, answers) == answers, key

out = Path(".cache/proof")
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    for engine in (pw.chromium, pw.webkit):
        b = engine.launch()
        for width in (1280, 390):
            p = b.new_page(viewport={"width": width, "height": 920})
            errors = []
            p.on("pageerror", lambda err, errors=errors: errors.append(str(err)))
            assert p.goto(sys.argv[1].rstrip("/") + "/decimals/").ok
            p.wait_for_load_state("networkidle")
            p.evaluate("document.fonts.ready")
            assert p.evaluate("document.body.scrollWidth<=innerWidth")
            assert p.evaluate("document.fonts.check('20px Pair')")
            p.screenshot(path=out / f"{engine.name}-{width}-decimals.png")

            def choose(label, option, p=p):
                p.get_by_role("combobox", name=label).click()
                p.get_by_role("option", name=option, exact=True).click()

            for kind, option in [
                ("validate", "Inset · 48 new strings"),
                ("inset-fresh", "Inset · first 48 (reuse)"),
                ("inset-repeat", "Inset · 3 repeated failures"),
                ("inset-legacy", "Inset · 21 prior cases"),
                ("confirm", "Pair · 48 new strings"),
                ("pair-fresh", "Pair · first 48 (reuse)"),
                ("pair-legacy", "Pair · 21 prior cases"),
                ("pair-repeat", "Pair · 3 repeated failures"),
                ("fresh", "Decimal · 48 new strings"),
                ("legacy", "Decimal · 21 prior cases"),
                ("repeat", "Decimal · 3 repeated failures"),
            ]:
                choose("Test set", option)
                panel = [
                    dict(r, candidate=r["inset"])
                    if option.startswith("Inset")
                    else dict(r, candidate=r["pair"])
                    if option.startswith("Pair")
                    else r
                    for r in rows
                    if r["kind"] == kind.removeprefix("pair-").removeprefix("inset-")
                ]
                values = p.locator(".dc-list code").all_text_contents()
                assert values == [
                    r[f][m] or "∅"
                    for r in panel
                    for f in fonts
                    for m in ["small", "large"]
                ]
                assert p.locator(".dc-list img").evaluate_all(
                    "ns=>ns.map(n=>n.src)"
                ) == [
                    "data:image/png;base64,"
                    + base64.b64encode(
                        (Path("public/decimal") / (r[f]["crop"] + ".png")).read_bytes()
                    ).decode()
                    for r in panel
                    for f in fonts
                ]
                if kind == "fresh":
                    choose("Show rows", "Decimal losses")
                    expected = sum(
                        any(
                            r["candidate"][m] != r["text"]
                            and r["arial"][m] == r["text"]
                            for m in ("small", "large")
                        )
                        for r in panel
                    )
                    assert p.locator(".dc-list tbody tr").count() == expected
            p.locator(".dc-scroll").evaluate("n=>n.scrollIntoView({block:'center'})")
            p.wait_for_load_state("networkidle")
            p.screenshot(path=out / f"{engine.name}-{width}-decimal-table.png")
            assert not errors, errors
            print(engine.name, width, len(records), "verified")
            p.close()
        b.close()
