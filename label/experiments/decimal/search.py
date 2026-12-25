"""From repo root run python lab/build.py then python experiments/decimal/search.py."""

import csv
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path.cwd()))
from lab import print as lab

OUT = Path(__file__).parent
BASE = lab.FACES["Hippocratic"]
TEXTS = [f".{i}0 mg" for i in range(10)] + [
    f"{i}.{j} mg" for i, j in product(range(10), repeat=2)
]
PROFILES = ("clean", "copy", "spread")


def evaluate(path, marked, sizes=range(5, 9)):
    original = lab.TEXTS
    try:
        lab.TEXTS = TEXTS
        face = lab.shape(path, marked)
    finally:
        lab.TEXTS = original
    for dpi, pt, text in product((203, 300), sizes, TEXTS):
        width, pair = lab.render(face, text, dpi, pt)
        for profile in PROFILES:
            ink, rest = [lab.thermal(im, profile) for im in pair]
            assert not ink[:, width:].any()
            dot = ink & ~rest
            near = Image.fromarray(rest.astype("uint8")).filter(
                ImageFilter.MaxFilter(3)
            )
            if not dot.any():
                status = "gone"
            elif (dot & np.asarray(near)).any():
                status = "touch"
            else:
                status = "clear"
            yield profile, status


def counts(results):
    counter = Counter(results)
    return [counter[p, s] for p in PROFILES for s in ("gone", "touch")]


def score(dimensions):
    with TemporaryDirectory() as folder:
        path = Path(folder) / BASE.name
        candidate(path, *dimensions)
        return dimensions, counts(evaluate(path, False))


def candidate(path, width, height):
    f = TTFont(BASE, recalcTimestamp=False)
    advance, _ = f["hmtx"]["period"]
    dot = f["glyf"]["period"]
    assert (dot.xMin, dot.xMax, dot.yMin, dot.yMax) == (139, 429, 0, 322)
    left = (advance - width) // 2
    for name in ("period", "period.scan"):
        glyph = f["glyf"][name]
        for i in range(glyph.endPtsOfContours[0] + 1):
            x, y = glyph.coordinates[i]
            glyph.coordinates[i] = (
                left + round((x - 139) * width / 290),
                round(y * height / 322),
            )
    f["hmtx"]["period"] = advance, left
    f.save(path)


if __name__ == "__main__":
    grid = list(product((180, 200, 220, 240, 260), (300, 322, 350, 380)))
    with ProcessPoolExecutor(max_workers=5) as pool:
        scores = list(pool.map(score, grid))
    columns = [f"{p}_{s}" for p in PROFILES for s in ("gone", "touch")]
    with (OUT / "grid.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["width", "height", *columns])
        for dimensions, values in scores:
            writer.writerow([*dimensions, *values])

    # Require clean and copied dots, then minimize collisions and changes to height.
    eligible = [
        (row[-1], abs(h - 322), w, h) for (w, h), row in scores if not any(row[:-1])
    ]
    _, _, width, height = min(eligible)
    with (
        TemporaryDirectory() as folder,
        (OUT / "results.csv").open("w", newline="") as file,
    ):
        path = Path(folder) / BASE.name
        candidate(path, width, height)
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            ["sizes", "ss01", "width", "height", *columns, "gains", "losses"]
        )
        for sizes in ((5, 6, 7, 8), (5.5, 6.5, 7.5, 8.5)):
            for marked in (False, True):
                before = list(evaluate(BASE, marked, sizes))
                after = list(evaluate(path, marked, sizes))
                pairs = list(zip(before, after, strict=True))
                gains = sum(a != "clear" and b == "clear" for (_, a), (_, b) in pairs)
                losses = sum(a == "clear" and b != "clear" for (_, a), (_, b) in pairs)
                meta = [" ".join(map(str, sizes)), int(marked)]
                writer.writerow([*meta, 290, 322, *counts(before), "", ""])
                writer.writerow([*meta, width, height, *counts(after), gains, losses])
