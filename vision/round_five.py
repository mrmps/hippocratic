"""Fifth search round. Keep the previously published holdout closed."""

import asyncio
import sys

from inter_design import DESIGNS, ROOT, make
from inter_search import capture

# i dot scale, i advance adjustment, l foot, l advance adjustment, one base, I arms
TRIALS = {
    "V35": (1.15, 0, 155, 0, False, 60),
    "V36": (1.20, 48, 155, 0, False, 60),
    "V37": (1.10, 26, 120, 0, False, 60),
    "V38": (1.10, 26, 145, -40, False, 60),
    "V39": (1.15, 0, 125, -24, True, 60),
    "V40": (1.10, 30, 140, -36, True, 110),
    "V41": (1, 0, 115, -36, False, 60),
    "V42": (1, 0, 155, 0, True, 60),
}


def build(name, weight, scale, spacing, foot, adjust, base, arms):
    params = list(DESIGNS["V32"])
    params[5], params[8] = foot, arms
    f = make(weight, params)
    glyf, metrics = f["glyf"], f["hmtx"]
    dot = glyf["i"]
    assert dot.endPtsOfContours == [3, 15]
    cx = metrics["i"][0] / 2
    for index in range(4, 16):
        x, y = dot.coordinates[index]
        dot.coordinates[index] = (
            round(cx + (x - cx) * scale),
            round(y + (y - 1300) * (scale - 1)),
        )
    dot.coordinates.translate((spacing // 2, 0))
    dot.recalcBounds(glyf)
    metrics["i"] = (metrics["i"][0] + spacing, dot.xMin)
    metrics["l"] = (metrics["l"][0] + adjust, glyf["l"].xMin)
    if base:
        g = glyf["one"]
        pts = list(g.coordinates)
        assert len(pts) == 8
        right, left = pts[1][0], pts[2][0]
        height = round(0.84 * (right - left))
        # Keep the shoulder and move the stem toward the optical centre.
        extension = 212 if weight == 400 else 170
        dx = -65
        coords = [
            (right + dx, pts[0][1]),
            (right + dx, height),
            (right + dx + extension, height),
            (right + dx + extension, 0),
            (95, 0),
            (95, height),
            (left + dx, height),
        ]
        coords.extend((x + dx if x >= left - 12 else x, y) for x, y in pts[3:])
        from fontTools.pens.ttGlyphPen import TTGlyphPen

        pen = TTGlyphPen(None)
        pen.moveTo(coords[0])
        for point in coords[1:]:
            pen.lineTo(point)
        pen.closePath()
        glyf["one"] = pen.glyph()
        glyf["one"].recalcBounds(glyf)
        metrics["one"] = (right + dx + extension + 95, glyf["one"].xMin)
    f.save(ROOT / f"{name}-{weight}.woff2")


if __name__ == "__main__":
    for name, settings in TRIALS.items():
        for weight in [400, 700]:
            build(name, weight, *settings)
    if "--capture" in sys.argv:
        asyncio.run(capture("fifth", list(TRIALS)))
