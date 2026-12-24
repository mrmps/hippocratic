"""Make blind review sheets, then freeze the review before revealing the fonts.

.venv/bin/python vision/inter_judge.py round1 V{01..12}
.venv/bin/python vision/inter_judge.py round1 --review /path/to/blinded-comments.json
.venv/bin/python vision/inter_judge.py round1 --replay
"""

import argparse
import base64
import hashlib
import json
import secrets
import string
from pathlib import Path

from playwright.sync_api import sync_playwright

LAB = Path("dist/interlab")
OUT = Path("artifacts/interlab")
FIELDS = {"form": 0.4, "spacing": 0.3, "recognition": 0.3}

STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#e2e8ec;color:#142536;display:grid;grid-template-columns:repeat(2,640px);gap:3px}
section{background:white;padding:16px 20px;font-synthesis:none;white-space:nowrap}
header{display:flex;align-items:center;gap:14px;font-size:26px;letter-spacing:0}
label{background:#ebf0f2;border-radius:6px;text-align:center;width:38px;font:bold 20px/38px Arial}
p{margin:9px 0}
.monitor{display:flex;background:#172936;color:#f6fbfa;padding:11px 14px;align-items:center;
font-size:14px;justify-content:space-between}
.monitor b{font-size:25px}
.line{border-top:1px solid #cfd9dd;padding-top:6px;display:flex;justify-content:space-between}
.detail{font-size:36px;display:flex;justify-content:space-between;align-items:baseline}
"""
CARD = """
<section style="font-family:f{code}">
<header><label>{code}</label><b>Clinical review</b>Ward C, room 138</header>
<p style="font-size:16px">Medication reconciliation was completed during the morning consult.</p>
<p class="line" style="font-size:13px"><b>Fluconazole suspension</b><span>15.75 mL</span><span>Oral</span><span>Scheduled 09:35</span></p>
<p class="line" style="font-size:12px"><b>Hydrocortisone acetate</b><span>0.25%</span><span>Topical</span><span>Reviewed 11:15</span></p>
<p class="line" style="font-size:11px">Specimen IL01-O7B8 &nbsp; / &nbsp; 11 Nov 2026 <span>Normal saline</span><b>1.05 mL/h &nbsp; • &nbsp; 87.6 kg</b></p>
<div class="monitor"><span>Bed 08</span><b>92 bpm</b><span>NIBP</span><b>128/76</b><span>SpO2</span><b>97%</b></div>
<div class="detail"><span>Il1 O0 8B</span><span>1.25 mg</span><b>rn m cl d</b></div>
</section>
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def render(name, order):
    css = STYLE
    hashes = {}
    for code, font in order.items():
        for weight in (400, 700):
            path = (
                Path(f"dist/room/inter-latin-{weight}-normal.woff2")
                if font == "Inter"
                else LAB / f"{font}-{weight}.woff2"
            )
            data = path.read_bytes()
            hashes[f"{code}-{weight}"] = digest(data)
            src = base64.b64encode(data).decode()
            css += f"@font-face{{font-family:f{code};font-weight:{weight};src:url(data:font/woff2;base64,{src})}}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1283, "height": 200})
        hashes["chromium"] = browser.version
        codes = list(order)
        for start in range(0, len(codes), 6):
            cards = "".join(CARD.format(code=c) for c in codes[start : start + 6])
            page.set_content(f"<meta charset=utf-8><style>{css}</style>{cards}")
            assert page.evaluate("""async () => {
              await document.fonts.ready
              return [...document.fonts].filter(f=>f.status==='loaded').length
            }""") == 2 * len(codes[start : start + 6])
            path = OUT / f"{name}-{start // 6 + 1}.png"
            hashes[path.name] = digest(page.screenshot(path=path, full_page=True))
        browser.close()
    return hashes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("fonts", nargs="*")
    parser.add_argument("--review", type=Path)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    LAB.mkdir(parents=True, exist_ok=True)
    key = LAB / f"{args.name}-key.json"
    report = OUT / f"{args.name}.json"
    if args.replay:
        saved = json.loads(report.read_text())
        assert render(args.name, saved["order"]) == saved["hashes"]
        return
    if key.exists() and args.review:
        reviews = json.loads(args.review.read_text())
        data = json.loads(key.read_text())
        assert set(reviews) == set(data["order"])
        scores = {}
        for code, font in data["order"].items():
            vals = reviews[code]
            assert vals["note"] and all(vals[k] * 4 in range(41) for k in FIELDS)
            scores[font] = round(sum(vals[k] * w for k, w in FIELDS.items()) + 1e-8, 1)
        for file, sha in data["hashes"].items():
            if file.endswith(".png"):
                assert digest((OUT / file).read_bytes()) == sha
        data.update(
            weights=FIELDS,
            reviews=reviews,
            scores=scores,
            judge="One blinded GPT-6 visual review. Not a human reading study.",
        )
        write(report, data)
        print(scores)
        return
    assert not key.exists() and not args.review and not report.exists()
    fonts = ["Inter", *args.fonts]
    assert 2 <= len(fonts) <= 26 and len(set(fonts)) == len(fonts)
    secrets.SystemRandom().shuffle(fonts)
    order = dict(zip(string.ascii_uppercase, fonts))
    write(key, {"order": order, "hashes": render(args.name, order)})
    print("Review key commitment", digest(key.read_bytes()))


if __name__ == "__main__":
    main()
