"""Run from the project root after building Hippocratic with ss01.

Failure modes: missing fonts, extra reflow, clipped values or units, disappearing
marks, and marks that vanish under fractional scaling or low contrast. Synthetic
cells, not vendor screenshots or a measure of clinical recognition.
"""

import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

OUT = Path("dist/lab")
FONTS = {
    "Liberation": "upstream/LiberationSans-Regular.ttf",
    "Hippocratic": str(OUT / "Hippocratic-Regular.woff2"),
}
SAMPLES = [
    "Propranolol20mg",
    ".10 MG/DAY",
    "1.7 MMOL/L",
    "10Units",
    "0.5 mL",
    "125 mcg",
    "1000 UNIT/ML",
    "5 IU",
]
ORIGIN = "http://screen.test/"
PAGE = """<!doctype html><meta charset="utf-8">
<style>
@font-face{font-family:ArialLocal;src:local("Arial"),local("ArialMT")}
@font-face{font-family:ArialLocal;src:local("Arial Bold"),local("Arial-BoldMT");font-weight:700}
body{margin:0;background:white;font:14px system-ui;font-synthesis:none}
section{display:grid;grid-auto-rows:24px;grid-auto-columns:160px;grid-auto-flow:column}
.cell{overflow:hidden;height:16px;line-height:16px;white-space:pre}
i{display:inline-block;width:0;height:0}
body:not(.off) .marked{font-feature-settings:"ss01" 1}
h2{margin:16px 0 6px;font-size:15px;color:#17493e}
b{font-size:13px;color:#374956}
</style>
"""
RENDER = """async ({fonts, samples})=>{
 const names = Object.keys(fonts)
 for(const name of names){
   const font = new FontFace(name, 'url(/'+fonts[name]+')')
   document.fonts.add(await font.load())
 }
 try{
   for (const w of [400,700]) await document.fonts.load(w+' 14px ArialLocal')
   names.unshift('Arial','Arial Bold')
 }catch{}
 names.push('Hippocratic + ss01')
 const rows = []
 for(const px of [10,11,12,13,14]) for(const ink of [24,160]) for(const width of [72,96,120]){
   for(const text of samples){
     const section = document.createElement('section')
     document.body.append(section)
     for(const name of names){
       const cell = document.createElement('div')
       cell.className='cell'
       const marked=name==='Hippocratic + ss01'
       if(marked) cell.classList.add('marked')
       const family=marked?'Hippocratic':name.startsWith('Arial')?'ArialLocal':name
       cell.style.cssText='font-size:'+px+'px;width:'+width+'px;color:rgb('+[ink,ink,ink]+');font-family:'+family
       if(name==='Arial Bold') cell.style.fontWeight=700
       cell.innerHTML='<span></span><i></i>'
       cell.firstChild.textContent=text
       section.append(cell)
     }
     rows.push({section,px,ink,width,text})
   }
 }
 await document.fonts.ready
 for(const row of rows){
   const cells=Array.from(row.section.children)
   row.widths=cells.map(c=>c.firstChild.getBoundingClientRect().width)
   const cell=cells.at(-1), token=cell.firstChild.firstChild
   const range = document.createRange(), match=/[0-9.]+/.exec(row.text)
   range.setStart(token,match.index)
   range.setEnd(token,match.index+match[0].length)
   const r=range.getBoundingClientRect()
   Object.assign(row,{x:cell.offsetLeft,y:cell.offsetTop,base:cell.lastChild.getBoundingClientRect().top,
                     left:r.left,right:r.right})
   delete row.section
 }
 return {rows,names}
}"""
PREVIEW = """({names, samples})=>{
 const sections=[...document.querySelectorAll('section')]
 document.body.className=''
 document.body.replaceChildren()
 document.body.style.padding='20px'
 document.body.style.width=(160*names.length)+'px'
 for(const [size,ink] of [[10,24],[12,24],[14,160]]){
   const h=document.createElement('h2')
   h.textContent=size+' px · '+(ink===24?'dark':'light')+' text · 96 px cells'
   document.body.append(h)
   const labels=document.createElement('section')
   for(const name of names){
     const label=document.createElement('b')
     label.textContent=name
     labels.append(label)
   }
   document.body.append(labels)
   const start=((size-10)*6+(ink===24?1:4))*samples.length
   document.body.append(...sections.slice(start,start+samples.length))
 }
}"""


def serve(route):
    path = route.request.url.removeprefix(ORIGIN)
    if path in FONTS.values():
        route.fulfill(path=path)
    elif not path:
        route.fulfill(body=PAGE, content_type="text/html")
    else:
        route.abort()


def capture(page):
    return np.array(Image.open(io.BytesIO(page.screenshot())).convert("L"), dtype=int)


def run(browser, scale):
    page = browser.new_page(
        viewport={"width": 800, "height": 24 * 30 * len(SAMPLES)},
        device_scale_factor=scale,
    )
    page.route("**/*", serve)
    page.goto(ORIGIN)
    grid = page.evaluate(RENDER, {"fonts": FONTS, "samples": SAMPLES})
    active = capture(page)
    page.evaluate("document.body.className='off'")
    delta = capture(page) - active
    names = grid["names"]
    overflow = dict.fromkeys(names, 0)
    changed = 0
    groups = {}
    for row in grid["rows"]:
        width = row["width"]
        for name, advance in zip(names, row["widths"]):
            overflow[name] += int(advance > width)
        changed += int(row["widths"][-1] != row["widths"][-2])
        key = "dark" if row["ink"] == 24 else "light"
        group = groups.setdefault(
            key, {"cases": 0, "numberClipped": 0, "cueMisses": []}
        )
        group["cases"] += 1
        if row["right"] > row["x"] + width:
            group["numberClipped"] += 1
            continue
        l, r = round(row["left"] * scale), round(row["right"] * scale)
        t, b = round(row["base"] * scale), round((row["y"] + 16) * scale)
        coverage = int((delta[t:b, l:r] >= 48).any(axis=0).sum()) / (r - l)
        if coverage < 0.75:
            group["cueMisses"].append(
                [row["text"], row["px"], width, round(coverage, 2)]
            )
    if scale == 1:
        page.evaluate(PREVIEW, {"names": names, "samples": SAMPLES})
        page.set_viewport_size({"width": 160 * len(names) + 40, "height": 840})
        page.screenshot(path=OUT / "screen.png", full_page=True)
    page.close()
    return {
        "dpr": scale,
        "cases": len(grid["rows"]),
        "overflow": overflow,
        "scanAdvanceChanges": changed,
        "cues": groups,
    }


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    report = {
        "chromium": browser.version,
        "samples": SAMPLES,
        "setup": "10–14 CSS px, 16 px line box, 72/96/120 px columns, gray 24/160 on white",
        "cue": "Added ink below the baseline vs ss01 off, at least 48/255 darker across 75% of numeric width. Excludes cropped numbers. Misses list text, size, width, coverage.",
        "runs": [run(browser, scale) for scale in (1, 1.25, 1.5)],
    }
    browser.close()
(OUT / "screen.json").write_text(json.dumps(report, indent=2) + "\n")
for result in report["runs"]:
    print(
        result["dpr"],
        result["overflow"],
        result["scanAdvanceChanges"],
        {key: len(val["cueMisses"]) for key, val in result["cues"].items()},
    )
    assert result["scanAdvanceChanges"] == 0
    assert result["overflow"]["Hippocratic + ss01"] == result["overflow"]["Hippocratic"]
    for group in result["cues"].values():
        assert group["numberClipped"] <= 3
        assert not group["cueMisses"], group
