"""Compile a numeric token recognizer into a separate, optional OpenType face."""

import shutil
from copy import deepcopy
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

out = Path("dist/lab")
out.mkdir(parents=True, exist_ok=True)


def compile_scan(font):
    cmap = font.getBestCmap()
    digits = [cmap[ord(c)] for c in "0123456789"]
    marks = [name + ".scan" for name in digits]
    tokens = digits + ["period", "comma", "hyphen", "slash"]
    for name in tokens:
        alt = name + ".scan"
        width, left = font["hmtx"][name]
        if name == "comma":
            # Leave a gap for the descender instead of filling in its tail.
            font["glyf"][alt] = deepcopy(font["glyf"][name])
            font["hmtx"][alt] = (width, left)
            continue
        pen = TTGlyphPen(None)
        font["glyf"][name].draw(pen, font["glyf"])
        pen.moveTo((0, -425))
        pen.lineTo((0, -240))
        pen.lineTo((width, -240))
        pen.lineTo((width, -425))
        pen.closePath()
        font["glyf"][alt] = pen.glyph()
        font["hmtx"][alt] = (width, 0)

    # Preserve the base font's pair positioning (notably the tightly kerned 11).
    alts = {name: name + ".scan" for name in tokens}
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        for sub in lookup.SubTable:
            assert sub.Format == 1
            for name, pairs in list(zip(sub.Coverage.glyphs, sub.PairSet)):
                for pair in list(pairs.PairValueRecord):
                    if pair.SecondGlyph in alts:
                        copy = deepcopy(pair)
                        copy.SecondGlyph = alts[pair.SecondGlyph]
                        pairs.PairValueRecord.append(copy)
                pairs.PairValueRecord.sort(key=lambda r: font.getGlyphID(r.SecondGlyph))
                pairs.PairValueCount = len(pairs.PairValueRecord)
                if name in alts:
                    sub.Coverage.glyphs.append(alts[name])
                    sub.PairSet.append(deepcopy(pairs))
                    sub.PairSetCount += 1

    units = ("mmol", "mcg", "mg", "ml", "iu", "units", "unit", "u", "g")
    contexts = []
    for unit in units:
        letters = " ".join(f"[{c} {c.upper()}]" for c in unit)
        contexts.extend([letters, "space " + letters])
    rules = [
        "@digits = [" + " ".join(digits) + "];",
        "@marked = [" + " ".join(marks) + "];",
        "feature calt {",
        "lookup EndDigit {",
    ]
    for suffix in contexts:
        rules.append(f"ignore sub @digits' {suffix} [a-z A-Z];")
        rules.append(f"sub @digits' {suffix} by @marked;")
    rules.extend(
        [
            "} EndDigit;",
            "lookup Run {",
            "rsub @digits' @marked by @marked;",
            "rsub @digits [period comma hyphen slash]' @marked by [period.scan comma.scan hyphen.scan slash.scan];",
            "rsub @digits' [period.scan comma.scan hyphen.scan slash.scan] by @marked;",
            "} Run;",
            "rsub period' @marked by period.scan;",
            "} calt;",
        ]
    )
    original = font["GSUB"]
    addOpenTypeFeaturesFromString(font, "\n".join(rules), tables=["GSUB"])
    extra = font["GSUB"].table
    font["GSUB"] = original
    table = original.table
    offset = len(table.LookupList.Lookup)
    for lookup in extra.LookupList.Lookup:
        for sub in lookup.SubTable:
            for rec in getattr(sub, "SubstLookupRecord", []):
                rec.LookupListIndex += offset
        table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    feature = extra.FeatureList.FeatureRecord[0]
    feature.Feature.LookupListIndex = [
        i + offset for i in feature.Feature.LookupListIndex
    ]
    table.FeatureList.FeatureRecord.insert(0, feature)
    table.FeatureList.FeatureCount += 1
    for script in table.ScriptList.ScriptRecord:
        for lang in [
            script.Script.DefaultLangSys,
            *[r.LangSys for r in script.Script.LangSysRecord],
        ]:
            if lang is None:
                continue
            lang.FeatureIndex = [i + 1 for i in lang.FeatureIndex]
            if lang.ReqFeatureIndex != 65535:
                lang.ReqFeatureIndex += 1
            if script.ScriptTag in ("latn", "DFLT"):
                lang.FeatureIndex.insert(0, 0)
            lang.FeatureCount = len(lang.FeatureIndex)


for style in ("Regular", "Bold"):
    f = TTFont(f"fonts/Hippocratic-{style}.ttf", recalcTimestamp=False)
    compile_scan(f)
    for record in f["name"].names:
        if record.nameID in (1, 3, 4, 6):
            family = "HippocraticScan" if record.nameID == 6 else "Hippocratic Scan"
            record.string = (
                record.toUnicode()
                .replace("Hippocratic", family)
                .encode(record.getEncoding())
            )
    for ext in ("ttf", "woff2"):
        f.flavor = None if ext == "ttf" else ext
        f.save(out / f"HippocraticScan-{style}.{ext}")
shutil.copy("fonts/OFL.txt", out)
shutil.copy("lab/index.html", out)
