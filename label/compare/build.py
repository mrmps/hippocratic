"""Render the exact benchmark masks. Desktop reference fonts are distributed as raster samples only."""

import argparse
import hashlib
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path("maude").resolve()))
from evaluate import BLURS, CUTS, SIZES, faces, measure

OUT = Path("dist/explorer/comparison")
OUT.mkdir(parents=True, exist_ok=True)
args = argparse.ArgumentParser()
args.add_argument(
    "--desktop",
    type=Path,
    help="Local directory with Arial, Tahoma and Verdana (macOS filenames)",
)
opts = args.parse_args()
styles = ["Regular", "Bold"]
sources = {}
versions = {}
for name, prefix in [
    ("Hippocratic", "fonts/Hippocratic"),
    ("Liberation Sans", "upstream/LiberationSans"),
]:
    sources[name] = [Path(f"{prefix}-{style}.ttf") for style in styles]
if opts.desktop:
    for name in ["Arial", "Tahoma", "Verdana"]:
        sources[name] = [
            opts.desktop / f"{name}{suffix}.ttf" for suffix in ["", " Bold"]
        ]
for slug in [
    "inter",
    "geist",
    "atkinson-hyperlegible-next",
    "source-sans-3",
    "roboto",
    "noto-sans",
]:
    d = Path("compare/node_modules/@fontsource") / slug
    name = json.loads((d / "metadata.json").read_text())["family"]
    paths = []
    for weight in [400, 700]:
        font = TTFont(
            d / "files" / f"{slug}-latin-{weight}-normal.woff2", recalcTimestamp=False
        )
        font.flavor = None
        path = Path(f"dist/{slug}-{weight}.ttf")
        font.save(path)
        paths.append(path)
    sources[name] = paths
for name, paths in sources.items():
    versions[name] = [
        {
            "version": TTFont(p)["name"].getDebugName(5),
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in paths
    ]
families = [[faces(p) for p in paths] for paths in sources.values()]
# Conservative subset of summaries explicitly describing a visual misread.
reading = {
    "1544104",
    "976225",
    "2965163",
    "3519478",
    "18639792",
    "24883905",
    "11681726",
    "2334703",
    "24532863",
    "648844",
    "772389",
    "624911",
    "2973890",
    "8624035",
    "841535",
}
reading = {"maude-" + i for i in reading} | {
    f"clinical-{i}" for i in (1, 4, 6, 7, 8, 9, 12)
}
cases = []
for path in ["maude/results.json", "artifacts/probes.json"]:
    report = json.loads(Path(path).read_text())
    assert (
        report["sizes"] == list(SIZES)
        and report["blur"] == list(BLURS)
        and report["thresholds"] == list(CUTS)
    )
    for row in report["cases"]:
        item = {k: v for k, v in row.items() if k != "scores"}
        item["reading"] = row["id"] in reading
        item["synthetic"] = path.startswith("artifacts")
        item["matched"] = (
            row["mechanism"] == "decimal"
            and row["a"].count(".") == 1
            and row["a"].replace(".", "") == row["b"]
        )
        frames = []
        normal = []
        item["results"] = []
        for fi, family in enumerate(families):
            if any(ord(c) not in family[0][0] for c in row["a"] + row["b"]):
                item["results"].append(None)
                continue
            stats = []
            for si, face in enumerate(family):
                tiles = []

                def capture(size, raster, tiles=tiles):
                    tiles.append(np.digitize(raster, CUTS).astype("uint8"))

                losses, _, margin = measure(face, row, capture)
                if fi < 2:
                    expected = row["scores"][styles[si]][
                        "afterAt" if fi == 0 else "beforeAt"
                    ]
                    assert np.flatnonzero(losses).tolist() == expected
                stats.append(
                    [
                        np.flatnonzero(losses).tolist(),
                        np.flatnonzero((np.array(margin) < 3) & ~losses).tolist(),
                    ]
                )
                frames.append(tiles)
                font = face[1][-1][1]
                img = Image.new(
                    "L", (int(max(font.getlength(row[k]) for k in ("a", "b"))) + 12, 64)
                )
                for k, y in [("a", 24), ("b", 56)]:
                    ImageDraw.Draw(img).text(
                        (5, y), row[k], font=font, fill=255, anchor="ls"
                    )
                normal.append(img)
            item["results"].append(stats)
        # 7 sizes stacked vertically, 3 blurs side by side. Four levels encode all 3 cutoffs.
        width = max(a.shape[1] for tiles in frames for a in tiles)
        h = sum(SIZES) * 6
        atlas = Image.new("L", (width * 3, h * len(frames)))
        for i, tiles in enumerate(frames):
            y = h * i
            for j, tile in enumerate(tiles):
                atlas.paste(Image.fromarray(tile * 85), (width * (j % 3), y))
                if j % 3 == 2:
                    y += tile.shape[0]
        atlas = atlas.convert("P", palette=Image.Palette.ADAPTIVE, colors=4)
        plain = Image.new("L", (max(m.width for m in normal), len(normal) * 64), 255)
        for i, m in enumerate(normal):
            plain.paste(Image.fromarray(255 - np.array(m)), (0, i * 64))
        for canvas, key, options in [(atlas, "grid", {"bits": 2}), (plain, "text", {})]:
            buf = io.BytesIO()
            canvas.save(buf, format="PNG", **options)
            data = buf.getvalue()
            item[key] = hashlib.sha256(data).hexdigest()[:16] + ".png"
            (OUT / item[key]).write_bytes(data)
        cases.append(item)
(OUT / "index.json").write_text(
    json.dumps(
        {
            "fonts": list(sources),
            "versions": versions,
            "cases": cases,
            "sizes": SIZES,
            "blur": BLURS,
            "cuts": CUTS,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
)
for file in ["index.html", "app.js"]:
    shutil.copyfile(Path("compare") / file, OUT / file)
for directory, files in {
    "examples": ["index.html", "comparison.pdf", "handoff.docx"],
    "fonts": [
        "Hippocratic.zip",
        "hippocratic.css",
        "Hippocratic-Regular.woff2",
        "Hippocratic-Bold.woff2",
        "OFL.txt",
    ],
    "upstream": ["LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LICENSE"],
    "tests": ["cases.json"],
}.items():
    target = OUT.parent / directory
    target.mkdir(exist_ok=True)
    for file in files:
        shutil.copyfile(Path(directory) / file, target / file)
shutil.copytree("dist/lab", OUT.parent / "lab", dirs_exist_ok=True)
for dpi in (203, 300):
    shutil.copyfile(f"bottles/{dpi}.png", OUT.parent / f"{dpi}.png")
shutil.copyfile("compare/gallery.html", OUT.parent / "gallery.html")
shutil.copyfile("compare/dashboard.html", OUT.parent / "index.html")
print(len(cases), list(sources))
subprocess.run([sys.executable, "compare/scenes.py"], check=True)
for file in ("Hippocratic.pdf","HippocraticLabel.zip","examples.png","bottles-203.png","bottles-300.png"):
    shutil.copyfile(Path("paper") / file, OUT.parent / file)
