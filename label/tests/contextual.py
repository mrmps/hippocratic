"""Independent Chromium raster probe of the shipped web fonts inside numbers."""

import base64
import io
import json
from pathlib import Path

import numpy as np
from browser import ORIGIN, serve
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

cases = json.loads(Path("tests/cases.json").read_text(encoding="utf8"))
examples = [row["a"] for row in cases if row["kind"] == "decimal"]
samples = examples + [f"{n}.{m} mL" for n in range(10) for m in range(10)]
sizes = [10.5, 11.5, 12.5, 13.5, 15.5, 17.5, 19.5, 21.5]
js = """async ([face,weight,samples,sizes])=>{
 await document.fonts.load(weight+' 16px '+face,'0.5')
 const c=document.createElement('canvas')
 c.width=400*sizes.length
 c.height=36*samples.length
 const ctx=c.getContext('2d')
 sizes.forEach((size,i)=>{
   ctx.font=weight+' '+size+'px '+face
   samples.forEach((text,j)=>{
      const blank=text.replace('.', ' ')
      if(Math.abs(ctx.measureText(text).width-ctx.measureText(blank).width)>.001 ||
          ctx.measureText(text).width>192) throw Error('Unmatched control '+text)
      ctx.fillText(text,i*400+4,j*36+26)
      ctx.fillText(blank,i*400+204,j*36+26)
   })
 })
 return c.toDataURL().split(',')[1]
}"""


def missing(page, face, weight):
    data = page.evaluate(js, [face, weight, samples, sizes])
    image = Image.open(io.BytesIO(base64.b64decode(data))).getchannel("A")
    results = []
    for blur in [0, 0.5, 0.9]:
        pixels = np.asarray(image.filter(ImageFilter.GaussianBlur(blur)))
        cells = pixels.reshape(len(samples), 36, len(sizes), 2, 200)
        for level in [90, 135, 180]:
            mask = cells >= level
            results.append((mask[:, :, :, 0] == mask[:, :, :, 1]).all((1, 3)))
    return np.stack(results, axis=-1)


def summarize(a, b):
    return {
        "total": a.size,
        "before": int(a.sum()),
        "after": int(b.sum()),
        "gained": int((a & ~b).sum()),
        "lost": int((b & ~a).sum()),
    }


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.route("**/*", serve)
    page.goto(ORIGIN)
    report = {"engine": browser.version, "sizes": sizes}
    for weight in [400, 700]:
        a, b = [missing(page, f, weight) for f in ["Control", "Hippocratic"]]
        n = len(examples)
        report[str(weight)] = {
            "incidentStrings": {
                s: summarize(a[i], b[i]) for i, s in enumerate(examples)
            },
            "synthetic": summarize(a[n:], b[n:]),
        }
    browser.close()
Path("artifacts").mkdir(exist_ok=True)
Path("artifacts/contextual.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
for weight in ["400", "700"]:
    group = report[weight]
    if group["synthetic"]["after"] >= group["synthetic"]["before"] or any(
        x["after"] > x["before"] for x in group["incidentStrings"].values()
    ):
        raise SystemExit("Contextual decimal gate failed")
