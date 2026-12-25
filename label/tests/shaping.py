"""Verify the two distribution formats and actual HarfBuzz output of the TTFs."""

import itertools
import json
import string
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont


def shape(font, text, kern):
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(font, b, {"kern": kern})
    return [
        (i.codepoint, i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for i, p in zip(b.glyph_infos, b.glyph_positions)
    ]


cases = json.loads(Path("tests/cases.json").read_text(encoding="utf8"))
terms = {r[key] for r in cases for key in ("a", "b")}
alphabet = string.ascii_letters + string.digits + string.punctuation + " "
probes = sorted(
    terms
    | {"".join(pair) for pair in itertools.product(alphabet, repeat=2)}
    | {f"{x:02}.{y:02}" for x in range(100) for y in range(100)}
)
results = {}
for style in ["Regular", "Bold"]:
    source = Path(f"upstream/LiberationSans-{style}.ttf")
    output = Path(f"fonts/Hippocratic-{style}.ttf")
    old = TTFont(source)
    cmap = old.getBestCmap()
    assert all(ord(c) in cmap for word in terms for c in word)
    for suffix in [".ttf", ".woff2"]:
        f = TTFont(output.with_suffix(suffix))
        assert f["name"].getDebugName(1) == "Hippocratic"
        assert f["name"].getDebugName(2) == style
        assert f["name"].getDebugName(0) == old["name"].getDebugName(0)
        assert f["name"].getDebugName(13) == old["name"].getDebugName(13)
        assert f.getBestCmap() == cmap
        assert old["OS/2"].fsType == f["OS/2"].fsType == 0
        assert all(old["hmtx"][k][0] == f["hmtx"][k][0] for k in old.getGlyphOrder())
        changed = {
            k
            for k in set(cmap.values())
            if old["glyf"][k].getCoordinates(old["glyf"])
            != f["glyf"][k].getCoordinates(f["glyf"])
        }
        point = f["glyf"]["period"]
        width, height = point.xMax - point.xMin, point.yMax - point.yMin
        advance = f["hmtx"]["period"][0]
        # Keep dots compact, centered and close to square even in future sweeps.
        assert 0.95 <= height / width <= 1.13
        assert height <= 0.26 * f["glyf"]["I"].yMax
        assert abs(point.xMin + point.xMax - advance) <= 2
        assert point.yMin == 0 and width <= 0.57 * advance
        assert changed == {"I", "period"}, changed
    a, b = [hb.Font(hb.Face(path.read_bytes())) for path in [source, output]]
    for text, kern in itertools.product(probes, [False, True]):
        if shape(a, text, kern) != shape(b, text, kern):
            raise ValueError((style, text, kern))
    results[style] = {
        "codepoints": len(cmap),
        "comparisons": len(probes) * 2,
        "changedOutlines": sorted(changed),
    }
print(results)
Path("artifacts").mkdir(exist_ok=True)
Path("artifacts/shaping.json").write_text(json.dumps(results, indent=2) + "\n")
