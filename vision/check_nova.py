"""Compare the released kit to the trial in Chromium. Run with the finalist ID."""

import csv
import json
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from inter_design import FILES, ROOT
from playwright.sync_api import sync_playwright

winner = sys.argv[1]
source = Path("fonts/nova")
out = Path("dist/nova-check")
out.mkdir(parents=True, exist_ok=True)
with open("web/public/crops.csv", newline="") as records:
    targets = sorted(
        {part for row in csv.DictReader(records) for part in row["expected"].split(" | ")}
    )
with ZipFile(source / "HippocraticNova.zip") as kit:
    css = kit.read("nova.css").decode()
    for weight in [400, 700]:
        trial = ROOT / f"{winner}-{weight}.woff2"
        original = TTFont(trial)
        for ext in ("woff2", "ttf"):
            key = f"Nova-{weight}.{ext}"
            data = kit.read(key)
            if ext == "woff2":
                assert data == (source / key).read_bytes()
            f = TTFont(BytesIO(data))
            assert f["name"].getDebugName(1) == "Hippocratic Nova"
            assert f["OS/2"].usWeightClass == weight
            assert set("".join(targets)).issubset(map(chr, f.getBestCmap()))
            assert f["hmtx"].metrics == original["hmtx"].metrics
            for n in f.getGlyphOrder():
                assert f["glyf"][n].getCoordinates(f["glyf"]) == original["glyf"][n].getCoordinates(
                    original["glyf"]
                ), n
        greek = f"inter-greek-{weight}-normal.woff2"
        for key in [greek, f"Nova-{weight}.woff2"]:
            kit.extract(key, out)
        css += f"@font-face{{font-family:Trial;font-weight:{weight};src:url({trial.resolve().as_uri()})}}"
        css += f"@font-face{{font-family:Trial;font-weight:{weight};src:url({(FILES / greek).resolve().as_uri()});unicode-range:U+0370-03FF}}"

proof = out / "proof.html"
proof.write_text(f"""<!doctype html><meta charset="utf-8"><style>{css}
body {{font:26px/1.65 "Hippocratic Nova";margin:28px}}
small {{display:block;font-size:14px}}
</style>Hippocratic Nova · {winner}
<div>I l 1 | O 0 · 0.15 mg · μg · 4.5 mL · 08:46 · 31.4</div>
<b>I l 1 | O 0 · 0.15 mg · μg · 4.5 mL · 08:46 · 31.4</b>
<small>Metoprolol succinate · hydroxyzine · hydroxyurea · nitroglycerin · lisinopril</small>""")
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 720, "height": 230})
    page.goto(proof.resolve().as_uri())
    report = page.evaluate(
        """async strings=>{
      const canvas=document.createElement('canvas')
      canvas.width=720;canvas.height=68
      const ctx=canvas.getContext('2d')
      function draw(face,weight,sz,s) {
         ctx.clearRect(0,0,720,68)
         ctx.font=weight+' '+sz+'px '+face
         ctx.fillText(s,5,45)
         return canvas.toDataURL()
      }
      const differences=[]
      let checks=0
      for(const weight of [400,700]){
        for(const face of ['Trial','Hippocratic Nova']){
          const loaded=await document.fonts.load(weight+' 14px '+face,'ABμ')
          if(loaded.length!==2)throw Error('Missing font '+face)
        }
        for(const s of strings)for(const sz of [12,16,23]){
          if(draw('Trial',weight,sz,s)!==draw('Hippocratic Nova',weight,sz,s))differences.push([s,sz,weight])
          checks++
        }
      }
      return {checks,differences}
    }""",
        targets,
    )
    page.screenshot(path=out / "proof.png")
    browser.close()
report["winner"] = winner
(out / "results.json").write_text(json.dumps(report, indent=2))
print(report)
assert not report["differences"]
