"""Build a self-contained comparison of the released Inter and Decimal files."""

import base64
import json
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont


def outline(f, g):
    s = f.getGlyphSet()
    p = DecomposingRecordingPen(s)
    s[g].draw(p)
    return p.value


D = Path("public")


def encoded(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def draw(f, g):
    s = f.getGlyphSet()
    p = SVGPathPen(s)
    s[g].draw(p)
    return p.getCommands()


glyphs = {}
styles = ""
for w in (400, 700):
    files = [f"public/Inter-{w}.woff2", f"public/decimal/{w}.ttf"]
    a, b = map(TTFont, files)
    for file, f in zip(files, ("InterRef", "Decimal")):
        styles += f"@font-face{{font-family:{f};font-weight:{w};src:url(data:font/{file.split('.')[-1]};base64,{encoded(file)})}}"
    cmap = {v: chr(k) for k, v in a.getBestCmap().items()}
    first = [a.getBestCmap()[ord(x)] for x in "Il1.0OB8ixS5"]
    glyphs[w] = []
    for g in dict.fromkeys(first + a.getGlyphOrder()):
        if outline(a, g) == outline(b, g) and a["hmtx"][g] == b["hmtx"][g]:
            continue
        glyphs[w].append(
            [
                g,
                cmap.get(g, ""),
                *[draw(f, g) for f in (a, b)],
                *a["hmtx"][g],
                *b["hmtx"][g],
            ]
        )
    assert len(glyphs[w]) == 258
data = json.loads(Path("public/shared.json").read_text())
cases = []
for r in data["rows"]:
    if r["kind"] == "fresh":
        continue
    a, b = [r["results"][f] for f in ("inter", "decimal")]
    if r["kind"] == "holdout" and all(
        r["text"] == f[m] for f in (a, b) for m in ("small", "large")
    ):
        continue
    cases.append(
        [
            r["text"],
            r["size"],
            r["setting"],
            r.get("source", ""),
            r["alternative"],
            *[[data["images"][f["crop"]], f["small"], f["large"]] for f in (a, b)],
        ]
    )
order = [
    "1.27",
    "402.8 mL/h",
    "1.8",
    ".1",
    "0.2ml",
    "78",
    "1.73 mmol/L",
    "2.61",
    "5mg/ml",
]
cases.sort(
    key=lambda x: (order.index(x[0]) if x[0] in order else 100 if x[3] else 101, x[1])
)
print(len(cases))
out = (
    Path("benchmark/atlas.html")
    .read_text()
    .replace("FONTS", styles)
    .replace("LICENSE", Path("public/decimal/OFL.txt").read_text())
)
for k, v in [("GLYPHS", glyphs), ("CASES", cases)]:
    out = out.replace(k, json.dumps(v, ensure_ascii=False).replace("</", "<\\/"))
(D / "Hippocratic-vs-Inter.html").write_text(out)
