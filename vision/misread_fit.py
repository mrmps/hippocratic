"""Recheck the 583 existing scene boundaries in Chromium with both packaged trial weights."""

import asyncio
import csv
import json
from pathlib import Path

from misreads import OUT
from nova_geometry import AUDIT, WEB, cap, probes
from playwright.async_api import async_playwright


async def main(folder="misreads", output=OUT):
    with (WEB / "crops.csv").open() as source:
        rows = [
            {
                "id": r["case"],
                "p": r["setting"],
                "truth": r["expected"],
                "font": "Trial",
                "boxes": json.loads(r["boxes_xywh"]),
                "scored": r["scored"] == "true",
            }
            for r in csv.DictReader(source)
            if r["font"] == "Nova"
        ]
    assert len(rows) == 583
    css = "".join(
        f"@font-face{{font-family:Trial;src:url({folder}/trial-{w}.woff2);font-weight:{w}}}"
        for w in [400, 700]
    )
    js = Path("scenes/compare.js").read_text()
    issues = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 640})
        await page.goto((WEB / "writing.json").resolve().as_uri())
        await page.set_content(
            "<style>"
            + css
            + """body{margin:0;display:grid;grid-template-columns:repeat(4,320px);grid-auto-rows:160px}
          .frame{position:relative;overflow:hidden;width:320px;height:160px;contain:strict}</style><body></body>"""
        )
        for name in ["records", "products", "devices", "workstation", "pack"]:
            await page.add_script_tag(path=f"scenes/{name}.js")
        await page.add_script_tag(
            content=js[js.index("const esc=") : js.index("const fonts=")]
            + js[js.index("const mounted=") : js.index("function updateFonts")]
        )
        await page.evaluate(
            cap.SETUP,
            {
                "cases": json.loads((WEB / "writing.json").read_text())["cases"],
                "fonts": ["Trial"],
                "css": Path("scenes/pack.css").read_text(),
            },
        )
        faces = (await probes(page, ["Trial"]))["Trial"]
        assert faces[0] == faces[1] and faces[2] == faces[3] and faces[0] != faces[2]
        for i in range(0, len(rows), 32):
            batch = rows[i : i + 32]
            for r, flags in zip(batch, await page.evaluate(AUDIT, batch), strict=True):
                if flags:
                    issues.append([r["id"], r["p"], r["scored"], flags])
        await browser.close()
    report = {"rows": len(rows), "faces": faces, "issues": issues}
    print(report)
    (output / "fit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    asyncio.run(main())
