"""Contour axes for the upright Nova masters. All zero preserves the original.

0: open the 6/9 terminals, retaining the stroke weight with angled cuts.
1: open 3 and 5, extend the middle bar on 3 and straighten the spine on 5.
2: square the 0 shoulders, enlarge the 8 counters and pinch the waist.
3: project a foot on 1, center its stem and increase the diagonal on 7.
"""

from fontTools.pens.ttGlyphPen import TTGlyphPen


def adjust(f, weight, params):
    tails, apertures, bowls, foot = params
    if weight not in (400, 700) or not all(0 <= p <= 1 for p in params):
        raise ValueError((weight, params))
    cmap, glyf = f.getBestCmap(), f["glyf"]
    for digit, strength, ends in (
        ("6", tails, [34, 51]),
        ("9", tails, [34, 51]),
        ("3", apertures, [52]),
        ("5", apertures, [38]),
        ("0", bowls, [15, 31]),
        ("8", bowls, [31, 47, 63]),
        ("1", foot, [7]),
        ("7", foot, [7]),
    ):
        if strength == 0:
            continue
        name = cmap[ord(digit)]
        g = glyf[name]
        if list(g.endPtsOfContours) != ends:
            raise ValueError(f"Unexpected master for {digit}")
        advance = f["hmtx"][name][0]
        points = g.coordinates

        def move(indices, dx, dy, points=points, strength=strength):
            for i in indices:
                x, y = points[i]
                points[i] = round(x + strength * dx), round(y + strength * dy)

        if digit in "69":
            direction = 1 if digit == "6" else -1
            for i, dx, dy in (
                (12, -44, 24),
                (13, -72, 68),
                (14, -80, 120),
                (15, -49, 53),
                (16, -36, 27),
                (17, -18, 0),
            ):
                move([i if direction == 1 else i - 10], direction * dx, direction * dy)
        elif digit in "35":
            move([3], 22, -28)
            move([4], 29, -65)
            move([5], 26, -48)
            move([6], 20, -22)
            if digit == "3":
                move([18, 19], -85, 0)
                move([31], 19, 18)
                move([32], 24, 43)
                move([33], 30, 63)
                move([34], 19, 26)
            else:
                move([22, 25], -55, 0)
                move([23, 24], 62, 0)
        elif digit == "0":
            for i, (x, y) in enumerate(points):
                # Preserve straight tangents at each extremum.
                dx = (0, 42, 51, 0, 0, 0, 51, 42)[i % 8]
                dy = (0, 0, 50, 63, 0, 63, 50, 0)[i % 8]
                move([i], dx if x > advance / 2 else -dx, dy if y > 744 else -dy)
        elif digit == "8":
            move([8, 9], 39, 0)
            move([23, 24], -39, 0)
            for i in range(32, 64):
                x, y = points[i]
                cy = points[36 if i < 48 else 52][1]
                move([i], (x - advance / 2) * 0.052, (y - cy) * 0.042)
        elif digit == "1":
            move([0, 1, 2, 3, 4, 7], -88, 0)
            move([5, 6], -12, 49)
            right, left = points[1][0], points[2][0]
            h = 160 if weight == 400 else 234
            lo, hi = left - round(232 * foot), right + round(187 * foot)
            if lo < left and hi > right:
                pen = TTGlyphPen(None)
                pen.moveTo(points[0])
                for point in [
                    (right, h),
                    (hi, h),
                    (hi, 0),
                    (lo, 0),
                    (lo, h),
                    (left, h),
                    *points[3:],
                ]:
                    pen.lineTo(point)
                pen.closePath()
                glyf[name] = g = pen.glyph()
        else:
            move([0, 7], -80, 0)
            move([0], -13, 0)
        g.recalcBounds(glyf)
        assert 0 < g.xMin and g.xMax < advance
        f["hmtx"][name] = advance, g.xMin
    return f
