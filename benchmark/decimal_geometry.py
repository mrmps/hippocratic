"""Run TRIAL=compact python benchmark/decimal_geometry.py from the project root.

Compare the 1.8 stress images with exact same-noise counterfactuals where
only the period ink disappears. No new model inference is used in this audit.
"""

import json
from pathlib import Path

import numpy as np
from evaluate import FONTS, TRIAL, face, read
from PIL import Image, ImageDraw, ImageFilter


def glyphs(font):
    ft, _ = face(font, 400)
    width = round(ft.getlength("1.8")) + 112
    x = 56
    layers = []
    for c in "1.8":
        im = Image.new("L", (width, 100))
        ImageDraw.Draw(im).text((x, 74), c, font=ft, fill=255, anchor="ls")
        layers.append(im)
        x += ft.getlength(c)
    return layers


def expose(image, shift, noise):
    dx, dy = shift * 64 / 7
    a = image.transform(
        image.size,
        Image.Transform.AFFINE,
        (1, 0, dx, 0, 1, dy),
        Image.Resampling.BILINEAR,
    )
    a = a.resize(noise.shape[::-1], Image.Resampling.LANCZOS).filter(
        ImageFilter.GaussianBlur(0.95)
    )
    ink = (np.asarray(a) + noise).clip(0, 255).astype("uint8")
    source = Image.fromarray(255 - ink)
    # The fitted tile is always height limited for these three short fields.
    scaled = source.convert("RGB").resize(
        (round(source.width * 60 / source.height), 60), Image.Resampling.BICUBIC
    )
    return source, 255 - np.asarray(scaled, dtype=float)[:, :, 0]


def run(font, index, repeats, *, extra_gap=0, small_dot=False):
    one, dot, eight = glyphs(font)
    if extra_gap:
        one = Image.fromarray(np.roll(np.asarray(one), -extra_gap, axis=1))
    if small_dot:
        left, top, right, bottom = dot.getbbox()
        patch = dot.crop((left, top, right, bottom)).resize(
            (8, 6), Image.Resampling.LANCZOS
        )
        dot = Image.new("L", dot.size)
        dot.paste(patch, (left, bottom - 6))
    ink = Image.fromarray(np.maximum.reduce([np.asarray(x) for x in [one, dot, eight]]))
    stripped = Image.fromarray(np.maximum(np.asarray(one), np.asarray(eight)))
    l, t, r, b = dot.getbbox()
    width = round(ink.width * 7 / 64)
    x1 = one.getbbox()[2]
    x8 = eight.getbbox()[0]
    values = []
    for phase in range(1 if repeats else 13, 1037):
        seed = 271828 + index * 10 + phase * 10000
        rng = np.random.default_rng(seed)
        shift = rng.uniform(-0.48, 0.48, 2)
        noise = rng.normal(0, 3, (11, width))
        source, a = expose(ink, shift, noise)
        _, no_dot = expose(stripped, shift, noise)
        sx = a.shape[1] / ink.width
        y = round(((t + b) / 2 - shift[1] * 64 / 7) * 0.6 - 0.5)
        # Measure the lightest point in the gap between the two digits
        # across a small band at the dot's center. Dark values mean more ink.
        start = round((x1 - shift[0] * 64 / 7) * sx)
        stop = round((x8 - shift[0] * 64 / 7) * sx)
        gap = a[y - 2 : y + 3, start:stop].mean(axis=0)
        item = {
            "maxDotContribution": float((a - no_dot).max()),
            "gapInk": float(gap.min()),
            "shiftX": shift[0],
            "shiftY": shift[1],
        }
        if phase <= len(repeats):
            f = repeats[phase - 1]["fields"][font]
            assert repeats[phase - 1]["phase"] == phase
            assert np.array_equal(source, Image.open(Path("public/reads") / f["image"]))
        values.append(item)

    def stats(group):
        return {k: round(float(np.mean([x[k] for x in group])), 3) for k in group[0]}

    result = {
        "advance64": face(font, 400)[0].getlength("1"),
        "dot64": [r - l, b - t],
        "gap64": [l - x1, x8 - r],
        "inputWidth": width,
        "scaledWidth": a.shape[1],
        "fresh1024": stats(values[-1024:]),
    }
    if not repeats:
        return result
    result["original12"] = stats(values[:12])
    for m in ("small", "large"):
        by_outcome = {}
        for row, v in zip(repeats, values[:12], strict=True):
            txt = row["fields"][font][m]
            outcome = txt if txt in ("1.8", "18") else "other"
            by_outcome.setdefault(outcome, []).append(v)
        result[m] = {k: {"n": len(g), **stats(g)} for k, g in by_outcome.items()}
    return result


if __name__ == "__main__":
    assert TRIAL == "compact"
    cases = read(Path("public/readings.json"))
    index = next(i for i, c in enumerate(cases) if c["id"] == "alert")
    repeats = [r for r in read(Path("public/repeats.json")) if r["id"] == "alert"]
    assert len(repeats) == 12
    output = {font: run(font, index, repeats) for font in FONTS}
    # Counterfactuals keep the crop width, 8 and period's left edge fixed.
    # These are raster measurements only, with no attached model results.
    for gap, small in ((7, False), (0, True), (7, True)):
        output[f"compactGap{10 + gap}Dot{'Small' if small else 'Original'}"] = run(
            "hippocratic", index, [], extra_gap=gap, small_dot=small
        )
    Path(".cache").mkdir(exist_ok=True)
    Path(".cache/decimal-geometry.json").write_text(json.dumps(output, indent=2) + "\n")
