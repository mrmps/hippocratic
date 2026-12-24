"""Audit web/public/crops.csv after node web/prepare.mjs on the original capture Mac."""

import asyncio
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import clinical_capture as cap
from peers import FAMILY, GROUPS
from PIL import Image
from playwright.async_api import async_playwright

WEB = Path("web/public")
OUT = Path("artifacts/interlab/geometry.json")
PEERS = GROUPS["peers"] + GROUPS["extra"]


def faces():
    css = Path("dist/room/faces.css").read_text()
    for weight, style in [(400, "Regular"), (700, "Bold")]:

        def face(name, path, extra="", weight=weight):
            return f"@font-face{{font-family:{name};font-weight:{weight};src:url({path}.woff2);{extra}}}"

        css += face("Clinical", f"Clinical-{style}")
        css += face("Refined", "Refined-Regular" if weight == 400 else "Clinical-Bold")
        css += face("Nova", f"Nova-{weight}")
        css += face("Nova", f"inter-greek-{weight}-normal", "unicode-range:U+0370-03FF;")
        css += face("PeerRoboto", f"roboto-latin-{weight}-normal")
        css += face("PeerRoboto", f"roboto-greek-{weight}-normal", "unicode-range:U+0370-03FF;")
        for name in PEERS:
            if name != "Roboto":
                local = FAMILY.get(name, name) + (" Bold" if weight == 700 else "")
                css += f'@font-face{{font-family:Peer{name};font-weight:{weight};src:local("{local}")}}'
    return css


def verify_images():
    rows = []
    with (WEB / "crops.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            digest = row["scene_rgb_sha256"]
            image = Image.open(WEB / "scenes" / (digest + ".webp")).convert("RGB")
            assert (
                image.size == (320, 160) and hashlib.sha256(image.tobytes()).hexdigest() == digest
            )
            boxes = json.loads(row["boxes_xywh"])
            assert all(0 <= x < x + w <= 320 and 0 <= y < y + h <= 160 for x, y, w, h in boxes)
            name = row["font"]
            rows.append(
                {
                    "id": row["case"],
                    "p": row["setting"],
                    "font": "Peer" + name if name in PEERS else name,
                    "truth": row["expected"],
                    "boxes": boxes,
                    "scored": row["scored"] == "true",
                }
            )
    return rows


# Reuse the scene mounting code, but measure complete target contents independently.
MOUNT, marker, _ = cap.SHOW.partition("  const clipped=[]")
assert marker
AUDIT = (
    MOUNT
    + """
 return [...document.querySelectorAll('.frame')].map((host,i)=>{
   position(host)
   const scene=host.getBoundingClientRect()
   const row=batch[i]
   const targets=[...host.shadowRoot.querySelectorAll('[data-focus],[data-option]')].filter(t=>
     (!t.querySelector('[data-option]')||row.p==='meter') &&
     !(row.p==='meter'&&t.hasAttribute('data-option')&&host.parentNode.record.c.illustration!==16))
   const issues=[]
   const labels=targets.map((t,j)=>{
      // Meter value and units are separate crops. Some meters display a warning icon.
      if(row.p==='meter'&&t.hasAttribute('aria-label'))t=t.querySelector('span')
      const range=document.createRange()
      range.selectNodeContents(t)
      const ink=range.getBoundingClientRect()
      const [x,y,w,h]=row.boxes[j]||[0,0,0,0]
      const left=scene.left+x,top=scene.top+y
      if(Math.max(left-ink.left,top-ink.top,ink.right-left-w,ink.bottom-top-h)>1)issues.push('outsideBox')
      for(let el=t;el;el=el.parentElement){
         const style=getComputedStyle(el)
         const b=el.getBoundingClientRect()
         if(['hidden','clip'].includes(style.overflowX)&&(ink.right>b.right+1||ink.left<b.left-1))issues.push('clippedX')
         if(['hidden','clip'].includes(style.overflowY)&&(ink.bottom>b.bottom+1||ink.top<b.top-1))issues.push('clippedY')
      }
      const style=getComputedStyle(t)
      if(style.textTransform!=='none'||!style.fontFamily.startsWith(row.font+','))issues.push('unexpectedStyle')
      return t.textContent
   })
   if(labels.length!==row.boxes.length||labels.join(row.p==='meter'?' ':' | ')!==row.truth)issues.push('targetMismatch')
   return [...new Set(issues)].sort()
 })
}
"""
)


async def probes(page, fonts):
    """Read actual rendered PostScript names, including missing-glyph fallback for mu."""
    await page.evaluate(
        """async fonts=>{
      for(const font of fonts)for(const weight of [400,700])for(const text of ['A','μ']){
        const probe=document.createElement('span')
        probe.style.font=weight+' 20px '+font+',Base'
        probe.textContent=text
        document.body.append(probe)
      }
      await document.fonts.ready
      const failed=[...document.fonts].filter(f=>f.status==='error')
      if(failed.length)throw Error(failed.map(f=>f.family+' '+f.weight).join())
    }""",
        fonts,
    )
    session = await page.context.new_cdp_session(page)
    await session.send("DOM.enable")
    await session.send("CSS.enable")
    root = (await session.send("DOM.getDocument"))["root"]["nodeId"]
    nodes = iter(
        (await session.send("DOM.querySelectorAll", {"nodeId": root, "selector": "body > span"}))[
            "nodeIds"
        ]
    )
    result = {}
    for font in fonts:
        names = []
        for _ in range(4):
            usage = await session.send("CSS.getPlatformFontsForNode", {"nodeId": next(nodes)})
            (face,) = usage["fonts"]
            names.append(face["postScriptName"])
        result[font.removeprefix("Peer")] = names
    await session.detach()
    return result


async def main():
    rows = verify_images()
    fonts = sorted({row["font"] for row in rows})
    assert len(fonts) == 16
    counts = Counter((r["id"], r["p"], r["font"]) for r in rows)
    assert len(counts) == 583 * len(fonts) and max(counts.values()) == 1
    cases = json.loads((WEB / "writing.json").read_text())["cases"]
    batches = iter(rows[i : i + 32] for i in range(0, len(rows), 32))
    issues = []
    js = Path("scenes/compare.js").read_text()

    async def worker(browser, index):
        page = await browser.new_page(viewport={"width": 1280, "height": 640})
        await page.goto((WEB / "writing.json").resolve().as_uri())
        await page.set_content(
            "<style>"
            + faces()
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
            cap.SETUP, {"cases": cases, "fonts": fonts, "css": Path("scenes/pack.css").read_text()}
        )
        report = await probes(page, fonts) if index == 0 else None
        for batch in batches:
            for row, flags in zip(batch, await page.evaluate(AUDIT, batch), strict=True):
                if flags or not row["scored"]:
                    issues.append(
                        (
                            row["id"],
                            row["p"],
                            row["font"].removeprefix("Peer"),
                            row["scored"],
                            flags,
                        )
                    )
        await page.close()
        return report

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        reports = await asyncio.gather(*(worker(browser, i) for i in range(6)))
        await browser.close()
    report = {
        "cells": len(rows),
        "verifiedSceneHashes": len(rows),
        "boxes": sum(len(r["boxes"]) for r in rows),
        "scored": sum(r["scored"] for r in rows),
        "flaggedOrExcluded": sorted(issues),
        "probeOrder": ["A Regular", "Greek mu Regular", "A Bold", "Greek mu Bold"],
        "renderedPostScriptNames": reports[0],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    rendered = reports[0]
    print(len(rows), "cells,", report["boxes"], "boxes,", len(issues), "flagged or excluded")
    assert len({names[0] for names in rendered.values()}) == len(fonts)
    for name, (normal, mu, bold, bold_mu) in rendered.items():
        expected = {"Atkinson": "Base", "Nova": "Inter"}.get(name, name)
        assert (mu, bold_mu) == (rendered[expected][0], rendered[expected][2]), name
        assert normal != bold, name
    assert all(not scored and "clippedX" in flags for _, _, _, scored, flags in issues)


if __name__ == "__main__":
    asyncio.run(main())
