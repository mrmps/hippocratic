"""Compare actual CSS font loading and layout in Playwright. Run from the repo root."""

import argparse
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ORIGIN = "http://hippocratic.test/"
PAGE = """<!doctype html><meta charset=utf-8>
<link rel="stylesheet" href="/fonts/hippocratic.css">
<style>
@font-face {font-family:Control;src:url(/upstream/LiberationSans-Regular.ttf);font-weight:400}
@font-face {font-family:Control;src:url(/upstream/LiberationSans-Bold.ttf);font-weight:700}
body {font-synthesis:none}
.cell {overflow:hidden;white-space:nowrap}
.wrap {overflow-wrap:anywhere}
dialog {width:250px;overflow:hidden}
button {font:inherit}
</style>
<main></main>
<dialog open>Order details<br>Patient supplied medication<br>Verification pending
<footer><button>OK</button> <button>Cancel</button></footer></dialog>"""

CHECK = """
async ({samples, sizes, widths}) => {
  const root = document.querySelector('main')
  const dialog = document.querySelector('dialog')
  const faces = ['Control', 'Hippocratic']
  const result = {comparisons:0, overflow:[0,0], newOverflow:0,
                  layoutChanges:0, failures:[], modal:[], narrowLabels:[]}
  const record = obj => { if(result.failures.length < 12) result.failures.push(obj) }
  function measure(el) {
    const cell = el.firstChild, wrap = el.lastChild
    const {width,height} = cell.firstChild.getBoundingClientRect()
    const lines = Array.from(wrap.firstChild.getClientRects(), r=>[r.width,r.height])
    return {width,height,lines,wrapHeight:wrap.offsetHeight}
  }
  for(const weight of [400,700]){
    for(const face of faces){
      const fonts = await document.fonts.load(weight+' 16px '+face, 'Il.1')
      if(!fonts.some(f=>f.status==='loaded' && f.weight===String(weight)))
        throw Error('Missing font: '+face+' '+weight)
    }
    for(const size of sizes){
      root.style.font = weight+' '+size+'px sans-serif'
      const rows = samples.map(text=>faces.map(face=>{
        const el = document.createElement('div')
        el.style.fontFamily=face
        el.innerHTML='<div class="cell"><span></span></div><div class="wrap"><span></span></div>'
        for(const span of el.querySelectorAll('span')) span.textContent=text
        root.append(el)
        return el
      }))
      for(const column of widths){
        root.style.width = column+'px'
        rows.forEach(([a,b],i)=>{
          const before=measure(a), after=measure(b)
          result.comparisons++
          const was=before.width>column, now=after.width>column
          result.overflow[0]+=Number(was)
          result.overflow[1]+=Number(now)
          if(!was && now) result.newOverflow++
          if(JSON.stringify(before)!==JSON.stringify(after)){
            result.layoutChanges++
            record({text:samples[i],size,weight,column,before,after})
          }
        })
      }
      root.replaceChildren()
    }
  }
  // Synthetic analogue of the VA CPRS large-text dialog regression.
  for(const face of faces) for(const size of [14,21,28]){
    dialog.style.font='400 '+size+'pt '+face
    const clipped = () => dialog.scrollHeight>dialog.clientHeight ||
      dialog.scrollWidth>dialog.clientWidth ||
      Array.from(dialog.querySelectorAll('button')).some(button=>{
        const r=button.getBoundingClientRect(), d=dialog.getBoundingClientRect()
        return !r.width || !r.height || r.bottom>Math.min(d.bottom,innerHeight) ||
               r.right>Math.min(d.right,innerWidth)
      })
    dialog.style.height='40px'
    const detected=clipped()
    dialog.style.height='auto'
    const pass=detected && !clipped()
    result.modal.push({face,points:size,fixedHeightClipDetected:detected,pass})
  }
  for (const weight of [400,700]) for (const px of [10,11,12,14,16,20,24]) {
    for (const ending of ['tartrate', 'succinate']) {
      const box=document.createElement('div')
      box.style.cssText='width:72px;overflow:hidden;white-space:nowrap'
      const line=document.createElement('div')
      line.style.cssText='font-family:Hippocratic;font-weight:'+weight+';font-size:'+px+'px'
      line.textContent='metoprolol '+ending
      box.append(line)
      root.append(box)
      const clipped=box.scrollWidth>box.clientWidth
      line.className='hippocratic-label'
      const bounds=box.getBoundingClientRect()
      const range=document.createRange()
      range.selectNodeContents(line)
      const rects=Array.from(range.getClientRects())
      const visible=rects.length>1 && rects.every(r=>r.left>=bounds.left-1 &&
        r.right<=bounds.right+1 && r.top>=bounds.top-1 && r.bottom<=bounds.bottom+1)
      result.narrowLabels.push({weight,px,ending,clipped,visible})
      box.remove()
    }
  }
  return result
}
"""


def serve(route):
    url = route.request.url
    if url == ORIGIN:
        return route.fulfill(body=PAGE, content_type="text/html")
    if url.startswith((ORIGIN + "upstream/", ORIGIN + "fonts/")):
        return route.fulfill(path=url[len(ORIGIN) :])
    route.abort()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--all", action="store_true", help="Also test Firefox and WebKit"
    )
    parser.add_argument(
        "--arial",
        action="store_true",
        help="Audit a locally installed Arial instead of Liberation Sans",
    )
    args = parser.parse_args()
    cases = json.loads(Path("tests/cases.json").read_text(encoding="utf-8"))
    if not cases:
        raise ValueError("Expected at least one regression pair")
    terms = {pair[k] for pair in cases for k in ("a", "b")}
    fixtures = [
        "Illness history",
        "Allergies reviewed at 11:30",
        "I l 1 | O 0",
        "Refill pending clinician review",
        "hydrALAZINE and hydrOXYzine",
    ]
    fixtures += [f"{n}.{d} mL" for n in (0, 1, 10, 11, 100) for d in range(10)]
    samples = sorted(terms.union(fixtures))
    params = {"sizes": [11, 13, 16, 24], "widths": [100, 164], "samples": samples}
    report = {
        "uniqueStrings": len(samples),
        "sizesPx": params["sizes"],
        "columnsPx": params["widths"],
        "weights": [400, 700],
        "overflowOrder": ["Arial" if args.arial else "Liberation Sans", "Hippocratic"],
        "engines": {},
    }
    engines = ["chromium", "firefox", "webkit"] if args.all else ["chromium"]
    with sync_playwright() as pw:
        for name in engines:
            executable = os.getenv(name.upper() + "_EXECUTABLE")
            browser = getattr(pw, name).launch(executable_path=executable)
            page = browser.new_page(viewport={"width": 360, "height": 800})

            def handle(route):
                if args.arial and route.request.url == ORIGIN:
                    html = PAGE.replace(
                        "url(/upstream/LiberationSans-Regular.ttf)", 'local("Arial")'
                    ).replace(
                        "url(/upstream/LiberationSans-Bold.ttf)", 'local("Arial Bold")'
                    )
                    return route.fulfill(body=html, content_type="text/html")
                return serve(route)

            page.route("**/*", handle)
            page.goto(ORIGIN)
            result = page.evaluate(CHECK, params)
            result["version"] = browser.version
            result["pass"] = (
                not result["layoutChanges"]
                and not result["newOverflow"]
                and all(row["pass"] for row in result["modal"])
                and len(result["narrowLabels"]) == 28
                and all(
                    row["clipped"] and row["visible"] for row in result["narrowLabels"]
                )
            )
            report["engines"][name] = result
            print(
                name,
                result["comparisons"],
                "comparisons, changes:",
                result["layoutChanges"],
                "new overflows:",
                result["newOverflow"],
                "pass:",
                result["pass"],
            )
            browser.close()
    path = Path("artifacts/arial.json" if args.arial else "artifacts/browser.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")
    if not all(row["pass"] for row in report["engines"].values()):
        raise SystemExit(f"Layout differs. Inspect {path}")


if __name__ == "__main__":
    run()
