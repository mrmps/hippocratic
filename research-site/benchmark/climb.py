"""Development-only glyph search with fixed advance widths.

Run OMP_THREAD_LIMIT=1 python benchmark/climb.py and repeat with --stress.
The second run emphasizes 7 and 8 px errors observed on the development set.
Phase 0 uses the original crop offsets. Phases 1 and 2 vary offset and noise.
The quadratic style penalty limits displacement. It does not predict preference.
"""

import io
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path

import numpy as np
from evaluate import VIEWS
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shape_ocr import infer

OUT = Path(".cache/climb")
WEIGHTS = (400, 700)
AXES = (
    "decimal radius",
    "decimal lift",
    "one flag",
    "four crossbar",
    "zero counter",
    "five arm",
    "eight waist",
    "digit width",
    "L foot",
    "g descender",
    "vowel width",
    "unit width",
)
STRESS = "--stress" in sys.argv
if STRESS:
    AXES += ("regular weight", "i dot", "hyphen", "O width", "D spine")
    VIEWS = VIEWS + [(8, 0.85, 400), (7, 0.95, 400)]
ZERO = (0,) * len(AXES)
PRIORITY = {
    "concentration",
    "alert",
    "heparin",
    "vfend",
    "oxygen",
    "target",
    "calibrator",
}


@cache
def master(w):
    f = TTFont(f"public/compact/Research-{w}.woff2", recalcTimestamp=False)
    f.flavor = None
    buf = io.BytesIO()
    f.save(buf)
    return buf.getvalue()


@cache
def bold():
    return TTFont(io.BytesIO(master(700)))


def build(p, w):
    f = TTFont(io.BytesIO(master(w)), recalcTimestamp=False)
    dot, lift, flag, bar, counter, arm, waist, width, foot, tail, letter, unit = [
        v / 4 for v in p[:12]
    ]
    if STRESS:
        weight, tittle, minus, oval, spine = [x / 4 for x in p[12:]]
    for ch in TARGETS:
        n = f.getBestCmap()[ord(ch)]
        g = f["glyf"][n]
        advance = f["hmtx"][n][0]
        center = (g.xMin + g.xMax) / 2
        if STRESS and w == 400 and weight:
            heavy = bold()["glyf"][n]
            assert (
                g.endPtsOfContours == heavy.endPtsOfContours and g.flags == heavy.flags
            )
            offset = (bold()["hmtx"][n][0] - advance) / 2
        for i, (x, y) in enumerate(g.coordinates):
            if STRESS:
                if w == 400 and weight:
                    bx, by = heavy.coordinates[i]
                    bx -= offset
                    x += (bx - x) * abs(weight) * 0.32
                    y += (by - y) * abs(weight) * 0.32
                if ch == "i" and i >= 4:
                    x += (x - center) * abs(tittle) * 0.17
                    y += (y - 1424) * abs(tittle) * 0.14 + abs(tittle) * 90
                if ch == "-":
                    x += (x - center) * abs(minus) * 0.17
                    y += (y - 630) * abs(minus) * 0.22
                if ch == "O":
                    x += (x - center) * oval * 0.06
                if ch == "D" and i >= 22 and x < center - 440:
                    x -= spine * 38
            if ch == ".":
                x += (x - center) * dot * 0.085
                y += (y - g.yMin) * dot * 0.085 + lift * 22
            if ch == "1" and i in (5, 6):
                x -= flag * 30
                y -= flag * 85
            if ch == "4" and i in (0, 1, 6, 7, 8, 9):
                y += bar * 48
            if ch == "0" and i >= 16:
                x += (x - center) * counter * 0.055
                y += (y - 745) * counter * 0.028
            if ch == "5" and i in (23, 24):
                x += arm * 62
            if ch == "8":
                x += waist * {
                    7: 13,
                    8: 30,
                    9: 30,
                    10: 13,
                    22: -13,
                    23: -30,
                    24: -30,
                    25: -13,
                }.get(i, 0)
            if ch == "L":
                if i in (4, 5):
                    x += foot * 42
                if i in (3, 4):
                    y += foot * 20
            if ch == "g" and y < 0:
                y += y * tail * 0.07
            if ch in "aeo":
                x += letter * (x - center) * 0.035
            if ch.isdigit() or ch in "mgr":
                x += (x - center) * (0.045 * width if ch.isdigit() else 0.035 * unit)
            g.coordinates[i] = round(x), round(y)
        g.recalcBounds(f["glyf"])
        assert g.xMin > 0 and g.xMax < advance, (ch, w, p)
        f["hmtx"][n] = (advance, g.xMin)
    for rec in f["name"].names:
        if rec.nameID in (1, 3, 4, 6):
            rec.string = (
                rec.toUnicode().replace("Compact", "Contour").encode(rec.getEncoding())
            )
    buf = io.BytesIO()
    f.save(buf)
    return buf.getvalue()


DEV = {
    "line-break",
    "calibrator",
    "dose",
    "vfend",
    "phenytoin",
    "concentration",
    "heparin",
    "carton",
    "oxygen",
    "target",
    "alert",
    "low",
}
CASES = [
    (i, r)
    for i, r in enumerate(json.loads(Path("public/readings.json").read_text()))
    if r["id"] in DEV
]
assert len(CASES) == len(DEV)
TARGETS = "01245789.Lmgraeo" + ("i-OCDFENV%vpnzl()" if STRESS else "")


def raster(ft, text, i, j, phase):
    size, blur, _ = VIEWS[j]
    width = round(ft.getlength(text)) + 112
    im = Image.new("L", (width, 100))
    ImageDraw.Draw(im).text((56, 74), text, fill=255, font=ft, anchor="ls")
    l, t, r, b = im.getbbox()
    assert min(l, t, width - r, 100 - b) > 4
    rng = np.random.default_rng(271828 + i * 10 + j + phase * 10000)
    dx, dy = rng.uniform(-0.48, 0.48, 2) * 64 / size
    a = im.transform(
        im.size, Image.Transform.AFFINE, (1, 0, dx, 0, 1, dy), Image.Resampling.BILINEAR
    )
    a = a.resize(
        (round(width * size / 64), round(100 * size / 64)), Image.Resampling.LANCZOS
    ).filter(ImageFilter.GaussianBlur(blur))
    return (
        (np.array(a, dtype=float) + rng.normal(0, 3, a.size[::-1]))
        .clip(0, 255)
        .astype("uint8")
    )


def score(job):
    p, phase = job
    faces = {w: ImageFont.truetype(io.BytesIO(build(p, w)), 64) for w in WEIGHTS}
    answers = []
    detail = 0
    errors = swaps = blank = clear = 0
    for i, c in CASES:
        for j, (_, _, w) in enumerate(VIEWS):
            crop = raster(faces[w], c["text"], i, j, phase)
            got = infer([crop], numeric=False)[0]
            answers.append(got)
            if STRESS and j >= 4:
                detail += (
                    1
                    - SequenceMatcher(None, c["text"], got).ratio()
                    + int(got != c["text"])
                ) * (2 if c["id"] in PRIORITY else 1)
            errors += got != c["text"]
            swaps += got == c["misread"]
            blank += not got
            clear += j == 0 and got != c["text"]
    penalty = sum(x * x for x in p) / 16
    return {
        "p": p,
        "phase": phase,
        "n": len(answers),
        "errors": errors,
        "swaps": swaps,
        "blank": blank,
        "clear": clear,
        "style": penalty,
        "loss": errors
        + (0.5 if STRESS else 3) * swaps
        + 0.5 * blank
        + clear
        + 0.12 * penalty
        + detail,
        "answers": answers,
    }


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rng = random.Random(1291)
    archive = {}

    def evaluate(batch, phase=0):
        jobs = [(p, phase) for p in dict.fromkeys(batch) if (p, phase) not in archive]
        for row in pool.map(score, jobs):
            archive[row["p"], phase] = row

    def rank(phase=0):
        return sorted(
            (p for p, i in archive if i == phase),
            key=lambda p: (sum(archive[p, k]["loss"] for k in range(phase + 1)), p),
        )

    with ProcessPoolExecutor(max_workers=int(os.getenv("WORKERS", "12"))) as pool:
        evaluate(
            [ZERO]
            + [
                tuple(q if k == j else 0 for k in range(len(AXES)))
                for j in range(len(AXES))
                for q in (-4, -2, 2, 4)
            ]
            + [tuple(rng.randint(-4, 4) for _ in AXES) for _ in range(96)]
        )
        for step in range(4):
            elite = rank()[:12]
            print(
                step,
                len(archive),
                archive[ZERO, 0]["errors"],
                archive[elite[0], 0]["errors"],
                flush=True,
            )
            batch = []
            while len(batch) < 120:
                a, b = rng.sample(elite, 2)
                p = tuple(
                    rng.choice((x, y)) if rng.random() > 0.24 else rng.randint(-4, 4)
                    for x, y in zip(a, b)
                )
                if (p, 0) not in archive and p not in batch:
                    batch.append(p)
            evaluate(batch)
        evaluate([ZERO] + rank()[:60], 1)
        evaluate([ZERO] + rank(1)[:24], 2)
    final = rank(2)
    choices = []
    for p in final:
        if any(sum((a - b) ** 2 for a, b in zip(p, q)) < 22 for q in choices):
            continue
        if p != ZERO:
            choices.append(p)
        if len(choices) == (8 if STRESS else 6):
            break
    for index, p in enumerate(choices, 1):
        folder = (
            OUT / f"s{index}" if STRESS else OUT if index == 1 else OUT / str(index)
        )
        folder.mkdir(exist_ok=True)
        for w in WEIGHTS:
            (folder / f"{w}.ttf").write_bytes(build(p, w))
    (OUT / ("stress.json" if STRESS else "search.json")).write_text(
        json.dumps(
            {
                "axes": AXES,
                "development": [r["id"] for _, r in CASES],
                "choices": choices,
                "runs": list(archive.values()),
            },
            ensure_ascii=False,
        )
    )
    print(len(archive), choices, flush=True)


if __name__ == "__main__":
    main()
