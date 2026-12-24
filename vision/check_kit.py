"""Exercise the distributable Nova archive without a local development server."""

import gzip
import hashlib
import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

source = Path("fonts/nova")
archive = source / "HippocraticNova.zip"
out = Path("dist/kit-check")
out.mkdir(parents=True, exist_ok=True)
with gzip.open("vision/table/nova.json.gz") as f:
    targets = sorted({t for row in json.load(f)["rows"] for t in row[5].split(" | ")})
report = {
    "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    "unique_fields": len(targets),
    "shaped": 0,
    "browser_runs": {},
}


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    assert all(g.codepoint > 0 for g in buf.glyph_infos), text
    return [
        (g.codepoint, p.x_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def check_weight(kit, weight, style):
    fonts = []
    for ext in ("ttf", "woff2"):
        name = f"Nova-{weight}.{ext}"
        raw = kit.read(name)
        if ext == "woff2":
            assert raw == (source / name).read_bytes()
        f = TTFont(BytesIO(raw), checkChecksums=2)
        info = f["name"].getDebugName
        assert info(1) == "Hippocratic Nova" and info(2) == style
        assert info(6) == "HippocraticNova-" + style
        assert info(5) == "Version 0.400" and "Inter Project Authors" in info(0)
        assert "openfontlicense.org" in info(14)
        assert f["OS/2"].usWeightClass == weight and f["OS/2"].fsType == 0
        assert f["head"].macStyle == int(weight == 700)
        assert f["OS/2"].fsSelection & 0x61 == (32 if weight == 700 else 64)
        assert not set(map(ord, "".join(targets))) - f.getBestCmap().keys()
        if ext == "woff2":
            f.flavor = None
            decoded = BytesIO()
            f.save(decoded)
            raw = decoded.getvalue()
        fonts.append(hb.Font(hb.Face(raw)))
    for text in targets + ["I l 1 O 0", "µg μg", "−4.5 °C", "0.05 mg/mL"]:
        assert shape(fonts[0], text) == shape(fonts[1], text), text
        report["shaped"] += 1


with TemporaryDirectory() as folder, ZipFile(archive) as kit:
    assert kit.testzip() is None
    assert kit.read("OFL.txt") == (source / "OFL.txt").read_bytes()
    assert "Hippocratic Nova" in kit.read("Install.txt").decode()
    assert len(kit.namelist()) == len(set(kit.namelist()))
    for item in kit.namelist():
        assert Path(item).name == item
        kit.extract(item, folder)
    proof = Path(folder) / "kit.html"
    html = """<!DOCTYPE html><meta charset="utf-8"><link href="nova.css" rel="stylesheet">
    <style>body{margin:24px;color:#132636}section{margin:16px 0;font-size:20px}span{display:inline-block;margin:4px 12px 4px 0}</style>
    <body class="hippocratic-nova">"""
    samples = {
        "latin": "I l 1 O 0 · 0.05 mg/mL · µg",
        "greek": "μΔβ",
        "fallback": "≤≥₂",
    }
    for weight, style in [(400, "Regular"), (700, "Bold")]:
        check_weight(kit, weight, style)
        html += f'<section style="font-weight:{weight}">'
        for kind, text in samples.items():
            html += f'<span id="{kind}{weight}">{text}</span>'
        html += "<div>Metoprolol · SpO₂ ≥ 90% · 12 μg · 4.5 mL · 31.4 mmol/L</div></section>"
    proof.write_text(html)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 800, "height": 220})
        errors = []
        page.on("requestfailed", lambda req: errors.append(req.url))
        page.goto(proof.as_uri())
        page.evaluate("document.fonts.ready")
        assert not errors, errors
        cdp = page.context.new_cdp_session(page)
        cdp.send("DOM.enable")
        cdp.send("CSS.enable")
        root = cdp.send("DOM.getDocument")["root"]["nodeId"]
        for weight in [400, 700]:
            for kind in samples:
                selector = f"#{kind}{weight}"
                node = cdp.send(
                    "DOM.querySelector", {"nodeId": root, "selector": selector}
                )
                runs = cdp.send("CSS.getPlatformFontsForNode", node)["fonts"]
                report["browser_runs"][selector] = runs
                assert runs and all(
                    r["isCustomFont"] == (kind != "fallback") for r in runs
                ), runs
                if kind == "latin":
                    style = "Bold" if weight == 700 else "Regular"
                    assert runs[0]["postScriptName"] == "HippocraticNova-" + style
                if kind == "greek":
                    assert len(runs) == 1 and runs[0]["postScriptName"] == (
                        "Inter-Bold" if weight == 700 else "Inter-Regular"
                    )
        page.screenshot(path=out / "sample.png", full_page=True)
        browser.close()
(out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
