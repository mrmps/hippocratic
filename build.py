"""Rebuild Hippocratic from unmodified Liberation Sans 2.1.5."""

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


def replace(font, name, glyph):
    # Preserve accented and non-Latin composites, including their point references.
    outlines = font["glyf"]
    saved = name + ".source"
    outlines[saved] = outlines[name]
    font["hmtx"][saved] = font["hmtx"][name]
    for key in font.getGlyphOrder():
        if outlines[key].isComposite():
            for component in outlines[key].components:
                if component.glyphName == name:
                    component.glyphName = saved
    outlines[name] = glyph
    glyph.recalcBounds(outlines)
    font["hmtx"][name] = font["hmtx"][name][0], glyph.xMin


def draw(style, bars, dot, pad=0, thick=211):
    f = TTFont(f"upstream/LiberationSans-{style}.ttf", recalcTimestamp=False)
    bold = style == "Bold"
    stem = f["glyf"]["I"]
    x, y, h = stem.xMin, stem.xMax, stem.yMax
    x += pad
    y -= pad
    thickness = thick if bold else 154
    p = TTGlyphPen(None)
    p.moveTo((x - bars, 0))
    for point in [
        (x - bars, thickness),
        (x, thickness),
        (x, h - thickness),
        (x - bars, h - thickness),
        (x - bars, h),
        (y + bars, h),
        (y + bars, h - thickness),
        (y, h - thickness),
        (y, thickness),
        (y + bars, thickness),
        (y + bars, 0),
    ]:
        p.lineTo(point)
    p.closePath()
    replace(f, "I", p.glyph())
    mark = f["glyf"]["period"]
    x, y, h = mark.xMin - 10, mark.xMax + 10, mark.yMax + dot
    p = TTGlyphPen(None)
    p.moveTo((x, 0))
    for point in [(x, h), (y, h), (y, 0)]:
        p.lineTo(point)
    p.closePath()
    replace(f, "period", p.glyph())
    # Replace the family, unique ID and vendor fields. Keep copyright and license.
    names = f["name"]
    names.names = [n for n in names.names if n.nameID in (0, 13, 14)]
    for key, value in {
        1: "Hippocratic",
        2: style,
        3: f"Hippocratic 0.101 {style}",
        4: f"Hippocratic {style}",
        5: "Version 0.101",
        6: f"Hippocratic-{style}",
        8: "Hippocratic contributors",
        10: "Modified from Liberation Sans 2.1.5. Changes to I and period.",
    }.items():
        for platform, encoding, language in [(3, 1, 1033), (1, 0, 0)]:
            names.setName(value, key, platform, encoding, language)
    f["head"].fontRevision = 0.101
    f["OS/2"].achVendID = "NONE"
    return f


PROFILES = {"Regular": (100, 150), "Bold": (24, 80, 18, 420)}

if __name__ == "__main__":
    for style, params in PROFILES.items():
        font = draw(style, *params)
        font.save(f"fonts/Hippocratic-{style}.ttf")
        font.flavor = "woff2"
        font.save(f"fonts/Hippocratic-{style}.woff2")
