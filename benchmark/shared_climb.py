"""Search fixed-width decimal alternates for Compact, before scoring unseen cases.

OMP_THREAD_LIMIT=1 TRIAL=compact python benchmark/shared_climb.py
"""

import io
import json
import random
import re
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

import climb
from decimal_shape import _one, _source
from fontTools.otlLib.builder import (
    ChainContextSubstBuilder,
    ChainContextualRule,
    SingleSubstBuilder,
)
from fontTools.ttLib import TTFont
from PIL import ImageFont
from shape_ocr import infer

AXES = (
    "stem inset",
    "flag extension",
    "foot percent",
    "dot shift",
    "dot width percent delta",
    "dot height percent delta",
    "lift",
)
RANGES = (
    range(32, 193, 32),
    range(-64, 97, 32),
    (0, 0, 0, 50, 75, 100),
    range(0, 65, 16),
    range(-30, 11, 10),
    range(-30, 11, 10),
    range(0, 97, 32),
)
BASE = (0,) * 7
ALTS = ("one.focus", "period.focus")
OLD = ("one", "period")
TRAIN = (
    "1.8",
    "1.8",
    "11.7",
    "1.83 mCi",
    "1.68 mmol/L",
    "21.7 mL/h",
    "1.95 kg",
    "21.9",
    "1.79",
    "1.8",
)
GUARD = (
    "1.03 mg",
    "1.07",
    "1.22 mL",
    "1.35 mg",
    "1.36",
    "1.52 mg/dL",
    "1.84",
    "11.1",
    "11.9",
    "21.4",
)


def encode(text, p):
    return re.sub(r"1\.(?=[0-9])", "\ue001\ue002", text)


def _preserve_kerning(f):
    # The two alternates are appended in glyph-ID order, so append coverage
    # and second-glyph records in that same order.
    for lookup in f["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            t = getattr(sub, "ExtSubTable", sub)
            if getattr(sub, "ExtensionLookupType", lookup.LookupType) != 2:
                continue
            coverage = t.Coverage.glyphs
            for old, alt in zip(OLD, ALTS, strict=True):
                if t.Format == 1:
                    for pair in t.PairSet:
                        for record in pair.PairValueRecord:
                            if record.SecondGlyph == old:
                                clone = deepcopy(record)
                                clone.SecondGlyph = alt
                                pair.PairValueRecord.append(clone)
                                break
                    if old in coverage:
                        t.PairSet.append(deepcopy(t.PairSet[coverage.index(old)]))
                else:
                    for classes in (t.ClassDef1.classDefs, t.ClassDef2.classDefs):
                        if old in classes:
                            classes[alt] = classes[old]
                if old in coverage:
                    coverage.append(alt)


def build(p, w=400):
    inset, extension, foot, offset, width, height, lift = p
    f = TTFont(io.BytesIO(_source(w)), recalcTimestamp=False)
    one, dot = [deepcopy(f["glyf"][n]) for n in OLD]
    for i, (x, y) in enumerate(one.coordinates):
        if i not in (5, 6):
            one.coordinates[i] = (x - inset, y)
    one = _one(one, 0, extension / 107, foot / 100, w)
    mid = (dot.xMin + dot.xMax) / 2
    for i, (x, y) in enumerate(dot.coordinates):
        dot.coordinates[i] = (
            round(mid + offset + (x - mid) * (100 + width) / 100),
            round(dot.yMin + lift + (y - dot.yMin) * (100 + height) / 100),
        )
    for old, alt, glyph in zip(OLD, ALTS, (one, dot), strict=True):
        advance = f["hmtx"][old][0]
        glyph.recalcBounds(f["glyf"])
        assert 0 < glyph.xMin < glyph.xMax < advance
        f["glyf"][alt] = glyph
        f["hmtx"][alt] = (advance, glyph.xMin)
    f.setGlyphOrder(f["glyf"].glyphOrder)
    _preserve_kerning(f)
    table = f["GSUB"].table
    ll = table.LookupList
    subs = []
    for old, alt in zip(OLD, ALTS, strict=True):
        sub = SingleSubstBuilder(f, None)
        sub.mapping[old] = alt
        sub.lookup_index = len(ll.Lookup)
        ll.Lookup.append(sub.build())
        subs.append([sub])
    context = ChainContextSubstBuilder(f, None)
    digits = {f.getBestCmap()[ord(c)] for c in "0123456789"}
    context.rules.append(ChainContextualRule([], [{n} for n in OLD], [digits], subs))
    ll.Lookup.append(context.build())
    ll.LookupCount = len(ll.Lookup)
    feature = next(
        r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag == "calt"
    )
    feature.LookupListIndex.append(ll.LookupCount - 1)
    feature.LookupCount = len(feature.LookupListIndex)
    for rec in f["name"].names:
        if rec.nameID in (1, 3, 4, 6):
            rec.string = (
                rec.toUnicode().replace("Compact", "Focus").encode(rec.getEncoding())
            )
    stream = io.BytesIO()
    f.save(stream)
    return stream.getvalue()


@lru_cache(40)
def _sim(p, w):
    f = TTFont(io.BytesIO(build(p, w)))
    for t in f["cmap"].tables:
        if t.isUnicode() and t.format in (4, 12):
            for i, name in enumerate(ALTS):
                t.cmap[0xE001 + i] = name
    stream = io.BytesIO()
    f.save(stream)
    stream.seek(0)
    return ImageFont.truetype(stream, 64, layout_engine=ImageFont.Layout.BASIC), set(
        f.getBestCmap()
    )


def simulator(p, w=400):
    return _sim(tuple(p), w)


def reads(p, guard):
    climb.VIEWS = [
        (10, 0.75, 400),
        (9, 0.8, 400),
        (8, 0.85, 400),
        (7, 0.95, 400),
        (11, 0.65, 700),
    ]
    for i, t in enumerate(GUARD if guard else TRAIN):
        for j in range(5) if guard else (1, 2, 3):
            w = climb.VIEWS[j][-1]
            ft = simulator(p, w)[0]
            img = climb.raster(ft, encode(t, p), 80000 + i, j, int(guard))
            got = infer([img], numeric=False)[0]
            yield got == t, got == t.replace(".", ""), j


def score(job):
    p, baseline, guard = job
    errors = regress = swaps = loss = 0
    for (ok, swap, j), (was, _, _) in zip(reads(p, guard), baseline, strict=True):
        regress += was and not ok
        errors += not ok
        swaps += swap
        loss += (not ok) * (1 + 3 * was + 4 * (j in (0, 4))) + 4 * swap
    penalty = sum((v / max(r)) ** 2 for v, r in zip(p, RANGES, strict=True))
    return loss + 0.025 * penalty, errors, regress, swaps


def search():
    rng = random.Random(32771)
    train, guard = [list(reads(BASE, g)) for g in [False, True]]
    scores = {}
    with ProcessPoolExecutor(12) as pool:
        batch = [BASE] + [tuple(rng.choice(r) for r in RANGES) for _ in range(240)]
        for epoch in range(6):
            batch = list(dict.fromkeys(p for p in batch if p not in scores))
            scores.update(
                zip(
                    batch,
                    pool.map(score, [(p, train, False) for p in batch]),
                    strict=True,
                )
            )
            top = sorted(scores, key=scores.get)[:40]
            print(epoch, len(scores), scores[top[0]], scores[BASE], flush=True)
            batch = []
            for _ in range(205):
                a, b = rng.sample(top, 2)
                batch.append(
                    tuple(
                        rng.choice((u, v)) if rng.random() < 0.68 else rng.choice(r)
                        for u, v, r in zip(a, b, RANGES, strict=True)
                    )
                )
        shortlist = [p for p in sorted(scores, key=scores.get) if p != BASE][:100]
        checked = dict(
            zip(
                shortlist,
                pool.map(score, [(p, guard, True) for p in shortlist]),
                strict=True,
            )
        )
    finalists = []
    for p in sorted(shortlist, key=lambda p: scores[p][0] + checked[p][0]):
        if all(
            sum(((x - y) / max(r)) ** 2 for x, y, r in zip(p, q, RANGES, strict=True))
            > 0.35
            for q in finalists
        ):
            finalists.append(p)
        if len(finalists) == 7:
            break
    result = {
        "count": len(scores),
        "axes": AXES,
        "finalists": finalists,
        "baseline": [scores[BASE], score((BASE, guard, True))],
        "metrics": [(scores[p], checked[p]) for p in finalists],
    }
    Path(".cache").mkdir(exist_ok=True)
    Path(".cache/shared_climb.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    search()
