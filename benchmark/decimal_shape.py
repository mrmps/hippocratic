"""Bounded outline and metric variations of the Compact decimal cluster."""

import io
from functools import cache

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

AXES = (
    "dot_width",
    "dot_height",
    "dot_lift",
    "dot_bearings",
    "one_flag",
    "one_foot",
    "one_bearings",
    "eight_width",
)


@cache
def _source(weight):
    font = TTFont(f"public/compact/Research-{weight}.woff2", recalcTimestamp=False)
    font.flavor = None
    stream = io.BytesIO()
    font.save(stream)
    return stream.getvalue()


def _one(glyph, shift, flag, foot, weight):
    points = [(x + shift, y) for x, y in glyph.coordinates]
    for i in (5, 6):
        x, y = points[i]
        points[i] = (x, y - round(107 * flag))
    if foot > 0:
        # Follow the outer contour clockwise, retaining the original stem.
        right, left = points[1][0], points[2][0]
        height = 146 if weight == 400 else 220
        lpad = max(1, round(foot * 208))
        rpad = max(1, round(foot * 82))
        points[1:3] = [
            (right, height),
            (right + rpad, height),
            (right + rpad, 0),
            (left - lpad, 0),
            (left - lpad, height),
            (left, height),
        ]
    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return pen.glyph()


def build(p, w=400):
    """Return a standalone TTF. Axes accept [-1,1], with no foot below zero."""
    right = p[8] if len(p) == 9 else 0
    if len(p) == 9:
        p = p[:8]
    if (
        not 0 <= right <= 1
        or w not in (400, 700)
        or len(p) != len(AXES)
        or not all(-1 <= a <= 1 for a in p)
    ):
        raise ValueError("Expected 8 normalized axes and a 400 or 700 weight")
    dw, dh, lift, space, flag, foot, pad, width = map(float, p)
    font = TTFont(io.BytesIO(_source(w)), recalcTimestamp=False)
    for ch in ".18":
        name = font.getBestCmap()[ord(ch)]
        glyph = font["glyf"][name]
        advance = font["hmtx"][name][0]
        center = (glyph.xMin + glyph.xMax) / 2
        if ch == "1":
            shift = round(pad * (141 if pad > 0 else 32))
            glyph = _one(glyph, shift, flag, foot, w)
            font["glyf"][name] = glyph
            advance += 2 * shift + round(224 * right)
        else:
            if ch == ".":
                shift = round(space * (122 if space > 0 else 50))
                advance += 2 * shift
                sx = 1 + dw * (0.17 if dw > 0 else 0.30)
                sy = 1 + dh * (0.17 if dh > 0 else 0.30)
                rise = lift * (88 if lift > 0 else 16)
            else:
                shift, rise, sy = 0, 0, 1
                sx = 1 + width * (0.06 if width > 0 else 0.09)
            for i, (x, y) in enumerate(glyph.coordinates):
                glyph.coordinates[i] = (
                    round(center + shift + sx * (x - center)),
                    round(glyph.yMin + rise + sy * (y - glyph.yMin)),
                )
        glyph.recalcBounds(font["glyf"])
        assert glyph.xMin > 0 and glyph.xMax < advance
        font["hmtx"][name] = (advance, glyph.xMin)
    for rec in font["name"].names:
        if rec.nameID in (1, 3, 4, 6):
            rec.string = (
                rec.toUnicode().replace("Compact", "Decimal").encode(rec.getEncoding())
            )
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()
