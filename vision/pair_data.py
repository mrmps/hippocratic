"""Synthetic image matcher corpora, with disjoint numeric identities across splits."""

import io
import random
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from misreads import FILES, design
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("dist/pair")
OUT = Path("artifacts/pair")
SETS = ["Verdana", "Trebuchet MS", "Georgia", "Times New Roman", "Courier New"]
# Third column marks the applicability of the reduced fraction layout.
ANCHORS = [
    ("−4.0", "+4.0", False),
    ("-2.00", "0.00", False),
    ("<75.000", "75000", False),
]
CONDITIONS = [
    (16, 0.15, 400, 1),
    (12, 0.55, 400, 4),
    (10, 0.8, 700, 7),
    (9, 1.05, 400, 11),
]


@lru_cache(None)
def face(name, w):
    if isinstance(name, tuple):
        f = design(name, w)
    elif isinstance(name, Path):
        f = TTFont(name / f"trial-{w}.woff2")
    elif name in ("Nova", "Inter"):
        f = TTFont(
            f"fonts/nova/Nova-{w}.woff2"
            if name == "Nova"
            else FILES / f"inter-latin-{w}-normal.woff2"
        )
    else:
        return ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/"
            + name
            + (" Bold" if w == 700 else "")
            + ".ttf",
            64,
        )
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    return ImageFont.truetype(io.BytesIO(b.getvalue()), 64)


@lru_cache(2048)
def plate(name, w, text, reduced):
    font = face(name, w)
    im = Image.new("L", (352, 80))
    a, b = text.split(".") if reduced and "." in text else (text, "")
    if b:
        a += "."
    x = (352 - font.getlength(a) - font.getlength(b) * 0.65) / 2
    assert x > 3, (name, text)
    ImageDraw.Draw(im).text((x, 63), a, font=font, anchor="ls", fill=255)
    if b:
        tmp = Image.new("L", (round(font.getlength(b)) + 4, 80))
        ImageDraw.Draw(tmp).text((0, 63), b, font=font, anchor="ls", fill=255)
        im.paste(
            tmp.resize((round(tmp.width * 0.65), 52)),
            (round(x + font.getlength(a)), 22),
        )
    l, t, r, d = im.getbbox()
    assert l > 0 and t > 0 and r < 352 and d < 80, (text, l, t, r, d)
    return im


@lru_cache(512)
def ref(text):
    return np.asarray(
        plate("Tahoma", 400, text, False).resize((88, 20), Image.Resampling.LANCZOS)
    )


def sample(name, s, alt, red, cond, seed):
    px, blur, w, noise = cond
    im = plate(name, w, s, red)
    rng = np.random.default_rng(seed)
    dx, dy = rng.uniform(-0.48, 0.48, 2) * 64 / px
    im = im.transform(
        im.size, Image.Transform.AFFINE, (1, 0, dx, 0, 1, dy), Image.Resampling.BILINEAR
    )
    im = im.resize((round(px * 5.5), round(px * 1.25)), Image.Resampling.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    pixels = np.array(im, dtype=float) + rng.normal(0, noise, (im.height, im.width))
    x = Image.fromarray(pixels.clip(0, 255).astype("uint8")).resize(
        (88, 20), Image.Resampling.BICUBIC
    )
    return np.stack([np.asarray(x), ref(s), ref(alt)])


def random_pair(r, k):
    num = str(r.randint(1, 98))
    frac = str(r.randint(0, 999)).zfill(3)[: r.randint(1, 3)]
    if k == 0:
        return "−" + num + "." + frac[:1], "+" + num + "." + frac[:1], False
    if k == 1:
        return "-" + num + "." + frac[:2], "0." + frac[:2], False
    if k == 2:
        return "<" + num + "." + frac, num + frac, False
    if k == 3:
        return num + "." + frac, num + frac, False
    if k == 4:
        return ">" + num + "." + frac[:2], "<" + num + "." + frac[:2], False
    if k == 5:
        return "-" + num + "." + frac[:1], num + "." + frac[:1], False
    prefix = str(r.randint(0, 9)) + "." + frac[:2]
    a, b = r.choice(
        ["68", "89", "17", "35", "38", "56", "02", "69", "13", "48", "06", "49"]
    )
    return prefix + a, prefix + b, k == 6


def identity(s):
    return s.lstrip("<>+−-").rstrip("0").rstrip(".") if "." in s else s.lstrip("<>+−-")


def splits():
    r = random.Random(7241)
    excluded = {identity(s) for pair in ANCHORS for s in pair[:2]}
    groups = {}
    for name, n in [("hold", 48), ("climb", 32), ("cal", 800), ("train", 7500)]:
        pairs = []
        used = set()
        while len(pairs) < n:
            pair = random_pair(r, len(pairs) % 8)
            values = {identity(s) for s in pair[:2]}
            if values & excluded or (name in ("climb", "hold") and values & used):
                continue
            pairs.append(pair)
            used.update(values)
        excluded.update(used)
        groups[name] = pairs
    return groups


def batch(job):
    i, pairs = job
    r = random.Random(i)
    rows = []
    for a, b, red in pairs:
        font = r.choice(SETS)
        cond = (
            r.randint(8, 17),
            r.uniform(0, 1.25),
            r.choice([400, 700]),
            r.uniform(0, 14),
        )
        seed = r.getrandbits(32)
        rows.extend(
            [sample(font, a, b, red, cond, seed), sample(font, b, a, red, cond, seed)]
        )
    return np.stack(rows)


if __name__ == "__main__":
    data = {}
    ROOT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(12) as pool:
        for j, (name, pairs) in enumerate(splits().items()):
            if name in ["cal", "train"]:
                data[name] = np.concatenate(
                    list(
                        pool.map(
                            batch,
                            [
                                (j * 10000 + i, pairs[i : i + 125])
                                for i in range(0, len(pairs), 125)
                            ],
                        )
                    )
                )
                print(name, data[name].shape, flush=True)
    np.savez(ROOT / "data.npz", **data)
