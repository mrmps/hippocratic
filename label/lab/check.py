"""Shape complete fields, check for accidental activation, missing marks, layout drift
and loss of text, then capture a browser rendering with scripting disabled."""

import json
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

out = Path("dist/lab")
cases = {
    "Propranolol20mg": "20",
    ".10 MG/DAY": ".10",
    "1.7 MMOL/L": "1.7",
    "10Units": "10",
    "0.005 mcg": "0.005",
    "12 mL": "12",
    "5U": "5",
    "12.50mg + 0.6 mL": "12.500.6",
    "2.50": "",
    "10 minutes": "",
    "Version 4.5.2": "",
    "MEDIUM/LARGE": "",
    "A 10 minute walk": "",
    "1,000 mg": "1,000",
    "1/2 mg": "1/2",
    "5-10 mg": "5-10",
    "2,5 mg": "2,5",
    "10 umbrellas": "",
    "2 groups": "",
    "16 mgmt": "",
    "No. 2": "",
}
for i in range(100):
    for unit in ("mg", "mL", "IU", "MCG", "units", "mmol/L"):
        for sep in ("", " "):
            number = f"{i}.{99 - i:02d}"
            cases[f"Example {number}{sep}{unit}"] = number

report = {}
for style in ("Regular", "Bold"):

    def load(path):
        return hb.Font(hb.Face(path.read_bytes()))

    ref = load(Path(f"fonts/Hippocratic-{style}.ttf"))
    scan = load(out / f"Hippocratic-{style}.ttf")
    for ext in ("ttf", "woff2"):
        with TTFont(out / f"Hippocratic-{style}.{ext}") as font:
            features = font["GSUB"].table.FeatureList.FeatureRecord
            assert [f.FeatureTag for f in features] == sorted(
                f.FeatureTag for f in features
            )
            (feature,) = [f.Feature for f in features if f.FeatureTag == "ss01"]
            assert (
                font["name"].getDebugName(feature.FeatureParams.UINameID)
                == "Underline quantities"
            )
            assert font["name"].getDebugName(1) == "Hippocratic"
            assert font["name"].getDebugName(5) == "Version 0.103"

    def shape(face, text, enabled=None):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(face, buf, {} if enabled is None else {"ss01": enabled})
        return [
            (g.cluster, g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)
        ]

    for text, want in cases.items():
        base = shape(ref, text)
        active = shape(scan, text, True)
        assert base == shape(scan, text) == shape(scan, text, False), text
        assert len(active) == len(base), text
        assert all(a[0] == b[0] and a[2:] == b[2:] for a, b in zip(active, base)), text
        got = "".join(text[a[0]] for a, b in zip(active, base) if a[1] != b[1])
        assert got == want, (text, got, want)
    report[style] = len(cases)
print(report)
(out / "shaping.json").write_text(json.dumps(report))
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(
        java_script_enabled=False, viewport={"width": 1100, "height": 850}
    )
    page.goto((out / "index.html").resolve().as_uri())
    page.screenshot(path=out / "proof.png", full_page=True)
    browser.close()
