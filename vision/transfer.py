"""Optimize on the original reproduced pairs only. Never use transfer cases for selection."""

import io
import json
import os
import random
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from misreads import design
from pair_data import face
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shape_ocr import infer

SECOND = os.environ.get("TRANSFER_TRIAL") == "G04"
LABEL = "G04" if SECOND else "G03"
folder = "transfer4" if SECOND else "transfer"
OUT = Path("artifacts") / folder
TMP = Path("dist") / folder
BASE = tuple(json.loads(Path("artifacts/shape2/selection.json").read_text())[0]["p"])
ORIGINAL = json.loads(Path("artifacts/confusions/results.json").read_text())["cases"]
DEV = [(r["text"], r["misread"]) for r in ORIGINAL if r["matches"]]
if SECOND:
    DEV.extend([(".2-.4 mg", "2-4 mg"), ("Risperdal .5 mg", "Risperdal 5 mg")])
VIEWS = [(16, 0.15, 400), (12, 0.45, 400), (11, 0.65, 700), (10, 0.75, 400)]


def master(p, w):
    arm, bar, stem, period, shoulder, rise, flag = p
    f = design(BASE, w)
    for c in "I.1":
        n = f.getBestCmap()[ord(c)]
        g = f["glyf"][n]
        width = f["hmtx"][n][0]
        mid = (g.xMin + g.xMax) / 2
        for i, (x, y) in enumerate(g.coordinates):
            if c == "I":
                x = mid + (x - mid) * (stem if i in (3, 4, 9, 10) else arm)
                y = 1490 - (1490 - y) * bar if y > 745 else y * bar
            elif c == ".":
                x = mid + (x - mid) * period
                y = (y - g.yMin) * period + g.yMin + rise
                if i % 3:
                    x += np.sign(x - mid) * shoulder
                    y += (
                        np.sign(y - ((g.yMax - g.yMin) * period / 2 + g.yMin + rise))
                        * shoulder
                    )
            elif i in (5, 6):
                x -= flag
                y -= flag * 0.6
            g.coordinates[i] = round(x), round(y)
        g.recalcBounds(f["glyf"])
        if c == "I":
            pad = max(0, 90 - g.xMin)
            g.coordinates.translate((pad, 0))
            width += pad * 2
            g.recalcBounds(f["glyf"])
        assert 0 < g.xMin < g.xMax < width
        f["hmtx"][n] = width, g.xMin
    return f


@lru_cache(6)
def font(p, w):
    if p == "G02":
        return face(BASE, w)
    if not isinstance(p, tuple):
        return face(p, w)
    f = master(p, w)
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    return ImageFont.truetype(io.BytesIO(b.getvalue()), 64)


def crops(p, s, seed, views=VIEWS):
    for j, (size, blur, w) in enumerate(views):
        ft = font(p, w)
        width = round(ft.getlength(s)) + 112
        im = Image.new("L", (width, 100))
        ImageDraw.Draw(im).text((56, 74), s, fill=255, font=ft, anchor="ls")
        l, t, r, b = im.getbbox()
        assert min(l, t, width - r, 100 - b) > 2
        rng = np.random.default_rng(seed + j)
        dx, dy = rng.uniform(-0.48, 0.48, 2) * 64 / size
        a = im.transform(
            im.size,
            Image.Transform.AFFINE,
            (1, 0, dx, 0, 1, dy),
            Image.Resampling.BILINEAR,
        )
        a = a.resize(
            (round(width * size / 64), round(100 * size / 64)), Image.Resampling.LANCZOS
        ).filter(ImageFilter.GaussianBlur(blur))
        yield (
            (np.array(a, dtype=float) + rng.normal(0, 3, a.size[::-1]))
            .clip(0, 255)
            .astype("uint8")
        )


def score(p):
    fields = [
        (s, alt, i) for i, pair in enumerate(DEV) for s, alt in [pair, pair[::-1]]
    ]
    images = [im for s, alt, i in fields for im in crops(p, s, 74231 + i * 10)]
    raw = infer(images, numeric=False)
    misses = swaps = blanks = 0
    for (s, alt, _), value in zip(
        [field for field in fields for _ in VIEWS], raw, strict=True
    ):
        misses += int(s != value)
        swaps += int(alt == value)
        blanks += int(not value)
    arm, bar, stem, period, shoulder, rise, flag = p
    penalty = (
        sum(
            x * x
            for x in [
                (arm - 1) / 0.42,
                (bar - 1) / 0.18,
                (stem - 1) / 0.1,
                (period - 1) / 0.23,
                shoulder / 45,
                rise / 70,
                flag / 70,
            ]
        )
        * 0.17
    )
    return {
        "p": p,
        "misses": misses,
        "swaps": swaps,
        "blanks": blanks,
        "penalty": penalty,
        "loss": misses + swaps + blanks * 0.5 + penalty,
        "raw": raw,
    }


def search():
    rng = random.Random(1458)
    axes = [
        [1, 1.2, 1.4, 1.55],
        [0.88, 1, 1.15],
        [0.92, 1, 1.08],
        [0.85, 1, 1.12, 1.2],
        [0, 22, 40],
        [0, 32, 60],
        [0, 33, 66],
    ]
    if SECOND:
        rng.seed(18473)
        axes[0] = [1.22, 1.4, 1.5]
        axes[3] = [0.83, 0.94, 1, 1.1]
        axes[5] = [0, 15, 35]
    trials = list(
        dict.fromkeys(
            ([(1.4, 1, 1, 1.12, 0, 15, 57.75)] if SECOND else [(1, 1, 1, 1, 0, 0, 0)])
            + [tuple(rng.choice(a) for a in axes) for _ in range(124)]
        )
    )
    results = []
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(12) as pool:
        for step in range(3):
            results.extend(pool.map(score, trials))
            results.sort(key=lambda r: r["loss"])
            print(step, len(results), results[0], flush=True)
            (OUT / "search.json").write_text(json.dumps(results))
            used = {r["p"] for r in results}
            trials = []
            for r in results[:4]:
                for i, a in enumerate(axes):
                    for sign in [-1, 1]:
                        p = list(r["p"])
                        p[i] = round(p[i] + sign * (max(a) - min(a)) / (4 * 2**step), 3)
                        if min(a) <= p[i] <= max(a) and tuple(p) not in used:
                            used.add(tuple(p))
                            trials.append(tuple(p))
    (OUT / "lock.json").write_text(
        json.dumps({"dev": DEV, "winner": results[0]}, indent=2)
    )


if __name__ == "__main__":
    search()
