"""Generate static Hippocratic designs from the same Inter files as the clinical table."""

import sys
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from string import ascii_letters, ascii_lowercase
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates

ROOT = Path("dist/interlab")
FILES = Path("compare/node_modules/@fontsource/inter/files")
# Tracking in font units, x-height growth (%), interpolation toward next weight,
# additional narrow tracking, decimal scale, lowercase l foot, dotted zero,
# optional aperture and r shoulder adjustment, extra I arm length, O scale.
DESIGNS = {
    "V01": (0, 0, 0, 0, 1.10, 125, False),
    "V02": (6, 1, 0, 10, 1.15, 140, True),
    "V03": (10, 2, 0, 14, 1.18, 155, False),
    "V04": (14, 0, 0.12, 6, 1.10, 140, False),
    "V05": (0, 2, 0.18, 12, 1.15, 135, True),
    "V06": (-5, 1, 0.09, 18, 1.08, 130, False),
    "V07": (4, 3, 0.12, 16, 1.12, 140, False),
    "V08": (0, 0, 0.24, 0, 1.08, 150, True),
    "V09": (12, 1, 0.04, 20, 1.20, 155, True),
    "V10": (-8, 2, 0, 22, 1.13, 140, False),
    "V11": (8, 0, 0, 26, 1.16, 165, True),
    "V12": (0, 1.5, 0.10, 0, 1.12, 155, False),
    "V13": (-5, 1, 0.09, 18, 1.08, 130, False, 1),
    "V14": (0, 1.5, 0.10, 0, 1.12, 155, False, 1.25),
    "V15": (10, 2, 0, 14, 1.18, 155, False, 1.25),
    "V16": (-6, 1.5, 0.10, 8, 1.1, 130, True, 0.65),
    "V17": (2, 2, 0.06, 10, 1.12, 135, True, 0.75),
    "V18": (0, 1, 0.12, 0, 1.08, 125, False, 0.55),
    "V19": (-4, 2.5, 0.10, 14, 1.10, 125, False, 1.5),
    "V20": (5, 1.5, 0.08, 6, 1.10, 140, False, 1.5),
    "V21": (10, 2, 0, 14, 1.18, 155, True),
    "V22": (10, 2, 0, 14, 1.18, 155, False, 0.45),
    "V23": (10, 2, 0.055, 14, 1.16, 155, False),
    "V24": (8, 2, 0, 16, 1.15, 145, False),
    "V25": (10, 2.6, 0, 14, 1.18, 155, False),
    "V26": (9, 1.5, 0.04, 15, 1.14, 140, True),
    "V27": (-5, 1, 0.09, 18, 1.08, 130, True),
    "V28": (-3, 1.25, 0.09, 18, 1.12, 130, False, 0.3),
}
for index, length in enumerate((60, 110, 155)):
    DESIGNS[f"V{29 + index}"] = DESIGNS["V03"] + (0, length, 1)
    DESIGNS[f"V{32 + index}"] = DESIGNS["V03"] + (0, length, 1.06)


def redraw(char, g, foot, weight, arm_extension):
    x, y, h = g.xMin, g.xMax, g.yMax
    p = TTGlyphPen(None)
    t = round(0.84 * (y - x))
    if char == "I":
        arm = (125 if weight == 400 else 110) + arm_extension
        for point in [
            (x - arm, h),
            (y + arm, h),
            (y + arm, h - t),
            (y, h - t),
            (y, t),
            (y + arm, t),
            (y + arm, 0),
            (x - arm, 0),
            (x - arm, t),
            (x, t),
            (x, h - t),
            (x - arm, h - t),
        ]:
            if point == (x - arm, h):
                p.moveTo(point)
            else:
                p.lineTo(point)
    else:
        end = y + foot
        knee = t + 120
        p.moveTo((x, h))
        p.lineTo((y, h))
        p.lineTo((y, knee))
        p.qCurveTo((y, t), (end - 25, t))
        p.lineTo((end, t))
        p.lineTo((end, 0))
        p.lineTo((end - 45, 0))
        p.qCurveTo((x, 0), (x, knee))
    p.closePath()
    return p.glyph()


def open_terminals(c, points, amount):
    # Inter 4.001's regular and bold masters have corresponding off-curve
    # points here. Taper the translation into the bowl to preserve tangents.
    def shift(start, factors, dx, dy):
        for i, factor in enumerate(factors, start):
            x, y = points[i]
            points[i] = (round(x + dx * amount * factor), round(y + dy * amount * factor))

    if c == "r":
        assert len(points) == 20
        shift(4, [0.1, 0.45, 0.85, 1, 1, 1, 1, 1, 1, 1, 1, 0.85, 0.55, 0.25], 0, 30)
    elif c == "c":
        assert len(points) == 38
        shift(10, [0.1, 0.4, 0.75, 1, 1, 0.75, 0.4, 0.1], -27, 40)
        shift(29, [0.1, 0.4, 0.75, 1, 1, 0.75, 0.4, 0.1], -27, -40)
    elif c == "e":
        assert len(points) == 40
        shift(33, [0.1, 0.52, 1, 1, 0.52, 0.1], -28, -29)
        shift(13, [0.75, 1, 1, 1, 1, 0.75, 0.25], 0, 13)


def make(weight, params):
    track, rise, blend, extra, period, foot, dot, *optional = params
    aperture, arm_extension, o_scale = optional + [0, 0, 1][len(optional) :]
    f = TTFont(FILES / f"inter-latin-{weight}-normal.woff2", recalcTimestamp=False)
    heavier = TTFont(FILES / f"inter-latin-{weight + 100}-normal.woff2")
    table = f["glyf"]
    metrics = f["hmtx"]
    cmap = f.getBestCmap()
    original = {
        c: deepcopy(table[cmap[ord(c)]].getCoordinates(table))
        for c in ascii_letters + "0123456789."
    }
    for c, (points, ends, flags) in original.items():
        name = cmap[ord(c)]
        advance = metrics[name][0]
        if blend:
            other = heavier["glyf"]
            pts2, ends2, flags2 = other[name].getCoordinates(other)
            if ends == ends2 and flags == flags2:
                shift = (advance - heavier["hmtx"][name][0]) / 2
                points = GlyphCoordinates(
                    (round(x + (a + shift - x) * blend), round(y + (b - y) * blend))
                    for (x, y), (a, b) in zip(points, pts2)
                )
        if c in ascii_lowercase:
            points = GlyphCoordinates(
                (x, round(y + max(0, min(y, 1118, (1490 - y) * 3)) * rise / 100)) for x, y in points
            )
        if c == "O" and o_scale != 1:
            points = GlyphCoordinates((round(x * o_scale), y) for x, y in points)
            advance = round(advance * o_scale)
        if aperture:
            open_terminals(c, points, aperture)
        if c == ".":
            points = GlyphCoordinates(
                (round(295 + (x - 295) * period), round(y * period)) for x, y in points
            )
        if c == "0" and dot:
            coords, _, fl = original["."]
            ends.append(len(points) + len(coords) - 1)
            points.extend(GlyphCoordinates((x - 295 + advance // 2, y + 620) for x, y in coords))
            flags.extend(fl)
        g = Glyph()
        g.coordinates, g.endPtsOfContours, g.flags = points, ends, flags
        g.numberOfContours = len(ends)
        g.program = deepcopy(table["I"].program)
        g.recalcBounds(table)
        if c in "Il":
            g = redraw(c, g, foot, weight, arm_extension)
        delta = track + (extra if c in "ifjrltn" else 0) if c.isalpha() else 0
        if c == "I":
            delta += 100 + 2 * arm_extension
        if c == "l":
            delta += foot - 60
        g.coordinates.translate(((delta if c != "l" else track + extra) // 2, 0))
        g.recalcBounds(table)
        table[name] = g
        metrics[name] = (advance + delta, g.xMin)
    f["OS/2"].sxHeight = round(f["OS/2"].sxHeight * (1 + rise / 100))
    return f


def build(name, params):
    ROOT.mkdir(parents=True, exist_ok=True)
    for w in (400, 700):
        f = make(w, params)
        f.save(ROOT / f"{name}-{w}.woff2")


def package(name, dest=Path("fonts/nova")):
    """Ship the evaluated contours with fresh names and coverage for Greek mu."""
    dest.mkdir(parents=True, exist_ok=True)
    contents = {"OFL.txt": (FILES.parent / "LICENSE").read_bytes()}
    (dest / "OFL.txt").write_text(contents["OFL.txt"].decode().rstrip() + "\n")
    family = "Hippocratic Nova"
    styles = []
    for weight, style in [(400, "Regular"), (700, "Bold")]:
        f = TTFont(ROOT / f"{name}-{weight}.woff2", recalcTimestamp=False)
        ps = "HippocraticNova-" + style
        f["head"].fontRevision = 0.400
        for record in f["name"].names:
            values = {
                1: family,
                2: style,
                3: "0.400;HIPN;" + ps,
                4: family + " " + style,
                5: "Version 0.400",
                6: ps,
            }
            if record.nameID in values:
                record.string = values[record.nameID].encode(record.getEncoding())
        f["OS/2"].achVendID = "HIPN"
        # The matched Greek and Latin subsets share the same micro outline.
        greek = TTFont(FILES / f"inter-greek-{weight}-normal.woff2")
        mu = greek.getBestCmap()[0x3BC]
        micro = f.getBestCmap()[0xB5]
        assert greek["hmtx"][mu] == f["hmtx"][micro]
        assert greek["glyf"][mu].getCoordinates(greek["glyf"]) == f["glyf"][micro].getCoordinates(
            f["glyf"]
        )
        for table in f["cmap"].tables:
            if table.isUnicode() and 0xB5 in table.cmap:
                table.cmap[0x3BC] = micro
        f["OS/2"].recalcUnicodeRanges(f)
        for flavor in ("woff2", None):
            f.flavor = flavor
            buf = BytesIO()
            f.save(buf)
            key = f"Nova-{weight}." + (flavor or "ttf")
            contents[key] = buf.getvalue()
            if flavor:
                (dest / key).write_bytes(contents[key])
        styles.append(
            f"@font-face {{ font-family: '{family}'; src: url('./Nova-{weight}.woff2') format('woff2'); font-weight: {weight}; font-style: normal; font-display: swap; }}"
        )
        # Match Chromium shaping across the boundary between the two test subsets.
        greek_key = f"inter-greek-{weight}-normal.woff2"
        contents[greek_key] = (FILES / greek_key).read_bytes()
        styles.append(
            f"@font-face {{ font-family: '{family}'; src: url('./{greek_key}') format('woff2'); font-weight: {weight}; font-style: normal; font-display: swap; unicode-range: U+0370-03FF; }}"
        )
    styles.append(
        ".hippocratic-nova { font-family: 'Hippocratic Nova', system-ui, 'Segoe UI Symbol', 'Apple Symbols', 'Noto Sans Symbols 2', sans-serif; }"
    )
    contents["nova.css"] = ("\n".join(styles) + "\n").encode()
    contents["Install.txt"] = (
        f"{family} 0.400 • {name} • Experimental\n\n"
        "Desktop — install both TTF files. Select Hippocratic Nova in your application.\n"
        "Web — serve nova.css alongside all four WOFF2 files and apply class='hippocratic-nova'.\n"
        "Latin subset and Greek mu included. The web stylesheet also loads the original Inter Greek subset for Greek text. Provide fallback fonts for other scripts.\n"
        "The CSS class uses system fonts for missing symbols such as ≤, ≥ and ₂. Check these on target devices, printouts and PDF exports. For desktop use, configure fallback in the host application. Only upright regular and bold are provided.\n"
        "Based on Inter 4.001 by The Inter Project Authors. Keep OFL.txt with redistributed files.\n"
        "Check line breaks and clipping before use. Model transcription results do not establish clinical safety.\n"
    ).encode()
    with ZipFile(dest / "HippocraticNova.zip", "w") as archive:
        for path, payload in contents.items():
            archive.writestr(ZipInfo(path), payload, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        package(sys.argv[1])
    else:
        for n, params in DESIGNS.items():
            build(n, params)
