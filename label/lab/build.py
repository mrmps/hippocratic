"""Add an opt-in OpenType stylistic set for marking numeric quantities."""

import shutil
from bisect import bisect_left
from copy import deepcopy
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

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
        "feature ss01 {",
        'featureNames { name "Underline quantities"; };',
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
            "} ss01;",
        ]
    )
    original = font["GSUB"]
    addOpenTypeFeaturesFromString(font, "\n".join(rules), tables=["GSUB", "name"])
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
    index = bisect_left(
        [r.FeatureTag for r in table.FeatureList.FeatureRecord], feature.FeatureTag
    )
    table.FeatureList.FeatureRecord.insert(index, feature)
    table.FeatureList.FeatureCount += 1
    for script in table.ScriptList.ScriptRecord:
        for lang in [
            script.Script.DefaultLangSys,
            *[r.LangSys for r in script.Script.LangSysRecord],
        ]:
            if lang is None:
                continue
            lang.FeatureIndex = [i + 1 if i >= index else i for i in lang.FeatureIndex]
            if index <= lang.ReqFeatureIndex < 65535:
                lang.ReqFeatureIndex += 1
            if script.ScriptTag in ("latn", "DFLT"):
                lang.FeatureIndex.insert(bisect_left(lang.FeatureIndex, index), index)
            lang.FeatureCount = len(lang.FeatureIndex)


for style in ("Regular", "Bold"):
    f = TTFont(f"fonts/Hippocratic-{style}.ttf", recalcTimestamp=False)
    compile_scan(f)
    f["head"].fontRevision = 0.103
    for record in f["name"].names:
        if record.nameID in (3, 5):
            record.string = (
                record.toUnicode()
                .replace("0.102", "0.103")
                .encode(record.getEncoding())
            )
        elif record.nameID == 10:
            record.string = (
                record.toUnicode() + " Optional quantity underlines (ss01)."
            ).encode(record.getEncoding())
    for ext in ("ttf", "woff2"):
        f.flavor = None if ext == "ttf" else ext
        f.save(out / f"Hippocratic-{style}.{ext}")
shutil.copy("fonts/OFL.txt", out)
shutil.copy("lab/index.html", out)

# A single kit works in desktop applications and on the web.

(out / "hippocratic.css").write_text(
    Path("fonts/hippocratic.css").read_text()
    + '\n.hippocratic-quantities {\n  font-feature-settings: "ss01" 1;\n}\n'
)
shutil.copy("lab/INSTALL.txt", out)
members = ["OFL.txt", "INSTALL.txt", "hippocratic.css"] + [
    f"Hippocratic-{s}.{ext}" for s in ("Regular", "Bold") for ext in ("ttf", "woff2")
]
kit = Path("release/Hippocratic.zip")
kit.parent.mkdir(exist_ok=True)
with ZipFile(kit, "w") as archive:
    for name in members:
        archive.writestr(
            ZipInfo(name), (out / name).read_bytes(), compress_type=ZIP_DEFLATED
        )
shutil.copy(kit, out)
