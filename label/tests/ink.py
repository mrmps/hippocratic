"""Rendered-image acceptance tests on the shipping TTFs, independent of the builder."""

import itertools
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

# Failure modes: two characters disappear together, a marker vanishes, stroke
# growth fuses neighbours, a control changes, or a gain hides losses at other sizes.
PAIRS = ["Il", "I1", "l1", "O0", "58"]
NEIGHBORS = [
    "Il",
    "ll",
    "II",
    "lI",
    "l1",
    "1l",
    "I1",
    "1I",
    "li",
    "il",
    "la",
    "lt",
    "ln",
    "In",
    "Ir",
    "l.",
    ".l",
]
NEIGHBORS = sorted(
    set(NEIGHBORS + [a + "." for a in "0123456789"] + ["." + a for a in "0123456789"])
)


def render(path, sizes, phases):
    # Fixed pen origin, common baseline. Both fonts have identical advances.
    samples = sorted(set("".join(PAIRS) + ".")) + NEIGHBORS
    canvas = Image.new("L", (len(samples) * 48, len(sizes) * len(phases) * 36))
    draw = ImageDraw.Draw(canvas)
    for row, (size, phase) in enumerate(itertools.product(sizes, phases)):
        face = ImageFont.truetype(path, size)
        for col, text in enumerate(samples):
            draw.text(
                (48 * col + 8 + phase, 36 * row + 27),
                text,
                font=face,
                fill=255,
                anchor="ls",
            )

    def split(image):
        cells = (
            np.asarray(image).reshape(-1, 36, len(samples), 48).transpose(2, 0, 1, 3)
        )
        return dict(zip(samples, cells))

    # If two glyphs have no empty column between them, flag for spacing review.
    gaps = {}
    raw = split(canvas)
    for pair in NEIGHBORS:
        columns = (raw[pair] >= 128).any(axis=1)
        gaps[pair] = (np.diff(columns.astype(int), axis=1) == 1).sum(axis=1) < 2
    losses = {key: [] for key in PAIRS + ["point"]}
    for blur, cut in itertools.product((0, 0.45, 0.8), (96, 144, 192)):
        tiles = split(canvas.filter(ImageFilter.GaussianBlur(blur)))
        for key in PAIRS:
            left, right = (tiles[c] >= cut for c in key)
            losses[key].extend(
                (
                    (left == right).all((1, 2)) | ~left.any((1, 2)) | ~right.any((1, 2))
                ).tolist()
            )
        losses["point"].extend((tiles["."] < cut).all((1, 2)).tolist())
    return {key: np.array(v) for key, v in losses.items()}, gaps


def compare(a, b):
    return {
        "total": len(a),
        "before": int(a.sum()),
        "after": int(b.sum()),
        "gained": int((a & ~b).sum()),
        "lost": int((b & ~a).sum()),
    }


if __name__ == "__main__":
    sizes = list(range(10, 25))
    phases = [0]
    results = {
        "freetype": features.version("freetype2"),
        "sizes": sizes,
        "phases": phases,
    }
    passed = True
    for style in ["Regular", "Bold"]:
        a, ga = render(f"upstream/LiberationSans-{style}.ttf", sizes, phases)
        b, gb = render(f"fonts/Hippocratic-{style}.ttf", sizes, phases)
        rows = {key: compare(a[key], b[key]) for key in a}
        rows["spacing"] = compare(
            np.concatenate(list(ga.values())), np.concatenate(list(gb.values()))
        )
        results[style] = rows
        print(style, rows)
        passed &= all(row["lost"] == 0 for row in rows.values())
        passed &= all(rows[k]["after"] < rows[k]["before"] for k in ["Il", "point"])
    results["pass"] = passed
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/ink.json").write_text(json.dumps(results, indent=2) + "\n")
    if not passed:
        raise SystemExit("Raster gate failed")
