"""Compact with a contextual alternate before the ASCII period."""

import io
from functools import cache

from decimal_shape import _source, build
from fontTools.otlLib.builder import (
    ChainContextSubstBuilder,
    ChainContextualRule,
    SingleSubstBuilder,
)
from fontTools.ttLib import TTFont
from PIL import ImageFont

ALT = "one.predot"


@cache
def build_pair(w=400, inset=0):
    font = TTFont(io.BytesIO(_source(w)), recalcTimestamp=False)
    if inset:
        # Move the stem toward the flag, retaining stem weight and advance.
        from copy import deepcopy

        glyph = deepcopy(font["glyf"]["one"])
        for i, (x, y) in enumerate(glyph.coordinates):
            if i not in (5, 6):
                glyph.coordinates[i] = (x - inset, y)
        font["glyf"][ALT] = glyph
        font["hmtx"][ALT] = font["hmtx"]["one"]
    else:
        finalist = TTFont(io.BytesIO(build((0, 0, 0, 0, 0, 1, 1, 0), w)))
        advance, left = finalist["hmtx"]["one"]
        font["glyf"][ALT] = finalist["glyf"]["one"]
        font["hmtx"][ALT] = (advance + 61, left)
    font.setGlyphOrder(font["glyf"].glyphOrder)

    # Append to the existing calt feature for DFLT and latn.
    table = font["GSUB"].table
    lookups = table.LookupList
    sub = SingleSubstBuilder(font, None)
    sub.mapping["one"] = ALT
    sub.lookup_index = len(lookups.Lookup)
    context = ChainContextSubstBuilder(font, None)
    context.rules.append(ChainContextualRule([], [{"one"}], [{"period"}], [[sub]]))
    lookups.Lookup.extend([sub.build(), context.build()])
    lookups.LookupCount = len(lookups.Lookup)
    calt = next(
        r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag == "calt"
    )
    calt.LookupListIndex.append(lookups.LookupCount - 1)
    calt.LookupCount = len(calt.LookupListIndex)

    for rec in font["name"].names:
        if rec.nameID in (1, 3, 4, 6):
            rec.string = (
                rec.toUnicode()
                .replace("Compact", "Inset" if inset else "Pair")
                .encode(rec.getEncoding())
            )
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


@cache
def simulator(w=400, inset=0):
    """BASIC layout only. Replace '1.' with '\ue001.' before drawing."""
    font = TTFont(io.BytesIO(build_pair(w, inset)))
    for table in font["cmap"].tables:
        if table.isUnicode() and table.format in (4, 12):
            table.cmap[0xE001] = ALT
    out = io.BytesIO()
    font.save(out)
    out.seek(0)
    return ImageFont.truetype(out, 64, layout_engine=ImageFont.Layout.BASIC), set(
        font.getBestCmap()
    )
