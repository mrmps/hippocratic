"""Open transcription of reconstructed clinical fields. Run from the project root."""

import functools
import hashlib
import json
import operator
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pair_data import face
from PIL import Image, ImageDraw, ImageFilter
from shape_ocr import infer

TMP = Path("dist/confusions")
OUT = Path("artifacts/confusions")
FONTS = ["Inter", "G02", "Arial"]
VIEWS = [(16, 0.15, 400), (12, 0.45, 400), (11, 0.65, 700), (10, 0.75, 400)]


def render(job):
    i, r, f = job
    result = []
    for v, (size, blur, w) in enumerate(VIEWS):
        font = face(TMP if f == "G02" else f, w)
        s = r["text"]
        width = round(font.getlength(s)) + 112
        master = Image.new("L", (width, 100))
        ImageDraw.Draw(master).text((56, 74), s, fill=255, font=font, anchor="ls")
        x, y, right, bottom = master.getbbox()
        assert min(x, y, width - right, 100 - bottom) > 2
        for repeat in range(4):
            rng = np.random.default_rng(r["seed"] + v * 4 + repeat)
            dx, dy = rng.uniform(-0.48, 0.48, 2) * 64 / size
            im = master.transform(
                master.size,
                Image.Transform.AFFINE,
                (1, 0, dx, 0, 1, dy),
                Image.Resampling.BILINEAR,
            )
            im = im.resize(
                (round(width * size / 64), round(100 * size / 64)),
                Image.Resampling.LANCZOS,
            ).filter(ImageFilter.GaussianBlur(blur))
            ink = np.asarray(im, dtype=float) + rng.normal(0, 3, im.size[::-1])
            crop = Image.fromarray(ink.clip(0, 255).astype("uint8"))
            a = infer([np.asarray(crop)], numeric=False)[0]
            crop = Image.fromarray(255 - np.array(crop))
            key = hashlib.sha256(crop.tobytes()).hexdigest()
            crop.save(TMP / (key + ".png"))
            result.append(
                {"i": i, "font": f, "view": v, "repeat": repeat, "ocr": a, "key": key}
            )
    return result


def run():
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with ZipFile("artifacts/shape2/G02.zip") as z:
        for w in [400, 700]:
            (TMP / f"trial-{w}.woff2").write_bytes(
                z.read(f"HippocraticTrialG02-{w}.woff2")
            )
    cases = json.loads(Path("vision/confusions.json").read_text())
    assert len({(r["text"], r["misread"]) for r in cases}) == len(cases)
    with ProcessPoolExecutor(12) as pool:
        rows = functools.reduce(
            operator.iadd,
            pool.map(render, [(i, r, f) for i, r in enumerate(cases) for f in FONTS]),
            [],
        )
    (TMP / "rows.json").write_text(json.dumps(rows))
    print(len(rows))


def vlm():
    from crop_reads import infer as transcribe

    rows = json.loads((TMP / "rows.json").read_text())
    images = {}
    for row in rows:
        if row["repeat"] != 0:
            continue
        key = row["key"]
        im = Image.open(TMP / (key + ".png")).convert("RGB")
        scale = min(248 / im.width, 60 / im.height)
        im = im.resize(
            (round(im.width * scale), round(im.height * scale)),
            Image.Resampling.BICUBIC,
        )
        tile = Image.new("RGB", (256, 64), "white")
        tile.paste(im, ((256 - im.width) // 2, (64 - im.height) // 2))
        images[key] = tile
    transcribe(images, TMP / ("2b.jsonl" if "--2b" in sys.argv else "08b.jsonl"))


if __name__ == "__main__":
    if "--vlm" in sys.argv:
        vlm()
    else:
        run()
