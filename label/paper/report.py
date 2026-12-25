"""Regenerate the illustrated paper and the GitHub figure from both result tables."""

import csv
import json
import shutil
from collections import Counter
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image
from playwright.sync_api import sync_playwright
from press import FACES, OUT, REPORTS, lab
from pypdf import PdfReader

label = "Hippocratic Label"
scenes = {
    r["a"]: r
    for r in json.loads(Path("dist/explorer/scenes.json").read_text())
    if r["id"]
    in {
        "maude-648844",
        "maude-976225",
        "maude-624911",
        "maude-1544104",
        "maude-8624035",
    }
}
assert set(scenes) == set(REPORTS)
scores = {n: Counter() for n in FACES}
for file in ("screen", "print", "units"):
    with (OUT / f"{file}.csv").open() as fp:
        for row in csv.DictReader(fp):
            score = scores[row["font"]]
            if file == "units":
                score["pairs"] += 1
                score["touch"] += int(row["touch"])
                continue
            key = row.get("set", "screen")
            score[key + "Total"] += 1
            score[key] += row["result"] == "clear"
            score["clip"] += int(row.get("clip16", 0))
for s in scores.values():
    assert (s["screenTotal"], s["reportTotal"], s["gridTotal"]) == (225, 210, 4620)
assert scores[label]["pairs"] == 588
assert scores[label]["clip"] <= scores["Hippocratic"]["clip"]
assert scores[label]["screen"] > scores["Liberation Sans"]["screen"]
assert scores[label]["report"] >= scores["Liberation Sans"]["report"]
with TTFont(FACES[label]) as current, TTFont(FACES["Hippocratic"]) as reference:
    for name in reference.getGlyphOrder():
        assert current["hmtx"][name][0] == reference["hmtx"][name][0], name
        if name not in ("period", "period.scan"):
            assert current["glyf"][name].compile(current["glyf"]) == reference["glyf"][
                name
            ].compile(reference["glyf"]), name
    dot = current["glyf"]["period"]
    assert dot.xMax - dot.xMin <= 290 and dot.yMax - dot.yMin <= 322
assert scores[label]["touch"] <= scores["Hippocratic"]["touch"]
before = "Arial" if "Arial" in FACES else "Liberation Sans"
best = max(
    (n for n in FACES if not n.startswith("Hippocratic")),
    key=lambda n: scores[n]["report"],
)
faces = {n: lab.shape(FACES[n], False) for n in {before, label, best, "Hippocratic"}}
art = Path("dist/figures")
art.mkdir(exist_ok=True)
shutil.copy(OUT / "screen.png", art / "screen.png")
shutil.copy(OUT / "HippocraticLabel-Regular.ttf", art / "label.ttf")
for style in ("Regular", "Bold"):
    shutil.copy(f"fonts/Hippocratic-{style}.ttf", art / f"{style}.ttf")


def panel(index, text, ref, pt, profile, caption):
    cells = []
    for side, name in enumerate((ref, label)):
        _, (ink, _) = lab.render(faces[name], text, 203, pt)
        mask = lab.thermal(ink, profile)
        assert not mask[:, 120:].any()
        file = f"{index}-{side}.png"
        Image.fromarray(~mask[:, :120]).resize(
            (1080, 288), Image.Resampling.NEAREST
        ).save(art / file)
        cells.append(f'<div><b>{name}</b><img src="{file}"></div>')
    kind = {"copy": "photocopy", "clean": "clean", "spread": "ink spread"}[profile]
    return f'<article><h3>{caption}<small>{pt} pt · 203 dpi · {kind}</small></h3><div class="pair">{"".join(cells)}</div></article>'


def source(i):
    r = scenes[REPORTS[i]]
    return f'<a href="{r["source"]}">MAUDE {r["id"][6:]}</a>'


def table():
    rows = ""
    for name, s in sorted(scores.items(), key=lambda item: -item[1]["screen"]):
        rows += (
            f"<tr><td>{name}</td>"
            + "".join(
                f"<td>{s[k]:,}</td>" for k in ("screen", "report", "grid", "clip")
            )
            + "</tr>"
        )
    return rows


extra = {}
for file, expected in (("validation", 72), ("validation-print", 84)):
    with (OUT / f"{file}.csv").open() as fp:
        checks = [r for r in csv.DictReader(fp) if r["font"] == label]
    assert len(checks) == expected
    extra[file] = str(sum(r["result"] == "clear" for r in checks))
parts = {
    **extra,
    "screen": str(scores[label]["screen"]),
    "print": str(scores[label]["report"]),
    "normal": panel(
        0, REPORTS[0], before, 6, "clean", "Both points survive a clean print"
    ),
    "figure": panel(1, REPORTS[0], before, 6, "copy", "A leading decimal disappears")
    + panel(2, REPORTS[1], best, 5.5, "copy", "A decimal between digits disappears")
    + panel(3, REPORTS[2], "Hippocratic", 6, "spread", "A failure under ink spread"),
    "extra": panel(
        4, REPORTS[3], before, 6, "copy", "A concentration with no leading zero"
    )
    + panel(5, REPORTS[4], before, 6, "copy", "A decimal before two digits"),
    "table": table(),
    "best": best,
    "bestCount": str(scores[best]["report"]),
    "screenBest": str(
        max(s["screen"] for n, s in scores.items() if not n.startswith("Hippocratic"))
    ),
    "unitBefore": str(scores["Hippocratic"]["touch"]),
    "unitAfter": str(scores[label]["touch"]),
    **{f"source{i}": source(i) for i in range(5)},
}
html = (OUT / "template.html").read_text()
for token, value in parts.items():
    html = html.replace("{{" + token + "}}", value)
assert "{{" not in html
(art / "index.html").write_text(html)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        viewport={"width": 816, "height": 1056}, device_scale_factor=2
    )
    page.goto((art / "index.html").resolve().as_uri())
    page.evaluate("document.fonts.ready")
    assert page.evaluate("Array.from(document.images).every(i=>i.naturalWidth>0)")
    for section in page.locator("section").all():
        assert (
            section.locator("footer").bounding_box()["y"]
            > section.locator("main").bounding_box()["y"]
            + section.locator("main").bounding_box()["height"]
        )
    page.locator("#examples").screenshot(path=OUT / "examples.png")
    page.pdf(
        path=OUT / "Hippocratic.pdf", prefer_css_page_size=True, print_background=True
    )
    browser.close()
pdf = PdfReader(OUT / "Hippocratic.pdf")
assert len(pdf.pages) == 3
assert sum(len(p.get("/Annots", [])) for p in pdf.pages) >= 5
