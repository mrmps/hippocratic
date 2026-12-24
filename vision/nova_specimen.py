"""Compare installed web kit against stock Inter in the running review."""

import json
from pathlib import Path
from statistics import median

from playwright.sync_api import sync_playwright

OUT = Path("artifacts/interlab")
cases = json.loads(Path("web/public/writing.json").read_text())["cases"]
strings = sorted(
    {s for c in cases if not c.get("synthetic") for s in (c["text"], c["mistakenFor"])}
)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        viewport={"width": 1240, "height": 800}, device_scale_factor=1.5
    )
    page.goto("http://127.0.0.1:3417/")
    styles = "".join(
        rule
        for rule in Path("web/app/theme.css").read_text().splitlines()
        if rule.startswith(
            ("@font-face{font-family:Inter;", "@font-face{font-family:Nova;")
        )
    )
    page.set_content(
        """<style>"""
        + styles
        + """
    body{padding:32px;margin:0;background:#ecf0f2;color:#13272f;font:16px Arial}
    main{display:grid;grid-template-columns:1fr 1fr;gap:20px}
    article{padding:24px;background:white;border-radius:12px}
    h1{margin:0 0 24px;font:600 24px Arial}
    small{font:14px Arial;color:#5a6a73}
    aside{font-size:54px;display:flex;justify-content:space-between;padding:6px 0 18px}
    section{padding:12px 0}
    section div{padding:5px 0;display:flex;justify-content:space-between;font-size:16px}
    footer{padding:14px;background:#13272f;border-radius:6px;color:white;font-size:17px}
    footer b{display:block;font-size:30px;margin-top:6px}
    p{line-height:1.5;font-size:13px}
    </style><main>"""
        + "".join(
            f"""
    <article style="font-family:{face}">
    <h1>{label}</h1>
    <small>Identifier characters</small>
    <aside><span>I l 1</span><span>O 0</span><span>rn m</span></aside>
    <small>Medication list</small>
    <section>
      <div><b>HydrALAzine</b><span>10 mg</span></div>
      <div><b>HydrOXYzine</b><span>10 mg</span></div>
      <div><span>Metoprolol succinate</span><span>12.5 mg</span></div>
      <div><span>Levothyroxine</span><span>25 μg</span></div>
    </section>
    <footer>Sample ID &nbsp; O1I8-102 &nbsp; · &nbsp; Demo
      <b>0.18 mL/h &nbsp; 31.4 &nbsp; 4.5 mg</b>
    </footer>
    <p>Medication reconciliation completed at 11:05. The patient brought a printed list from the outpatient clinic. Repeat observations are due at 14:30.</p>
    </article>"""
            for face, label in [("Inter", "Inter"), ("Nova", "Hippocratic Nova")]
        )
        + "</main>"
    )
    measures = page.evaluate(
        """async strings=>{
      const ctx=document.createElement('canvas').getContext('2d')
      const result={}
      for(const face of ['Inter','Nova']){
        result[face]=[]
        for(const weight of [400,700]){
          const font=weight+' 14px '+face
          const loaded=await document.fonts.load(font,'ABCμ')
          if(loaded.length!==2)throw Error('Missing font '+font)
          ctx.font=font
          result[face].push(strings.map(s=>ctx.measureText(s).width))
        }
      }
      await document.fonts.ready
      document.body.style.height='fit-content'
      return result
    }""",
        strings,
    )
    page.locator("body").screenshot(path=OUT / "specimen.png")
    browser.close()
widths = {}
for i, w in enumerate([400, 700]):
    change = [
        100 * (b / a - 1)
        for a, b in zip(measures["Inter"][i], measures["Nova"][i], strict=True)
    ]
    widths[w] = {
        "count": len(change),
        "medianPercent": round(median(change), 3),
        "maxPercent": round(max(change), 3),
        "widest": strings[change.index(max(change))],
    }
print(widths)
(OUT / "widths.json").write_text(json.dumps(widths, indent=2) + "\n")
