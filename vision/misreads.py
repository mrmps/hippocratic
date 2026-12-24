"""Run dist/vision-env/bin/python vision/misreads.py search|refine|signs|evaluate [--2b].
Each stage requires both readers before advancing. Run from the project root."""

import hashlib
import io
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont
from inter_design import DESIGNS, FILES, make
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path("artifacts/misreads")
TEMP = Path("dist/misreads")
BASE = ["Inter", "Nova", "Arial"]
# Scale relative to Inter, additional period width, digit tracking, weight interpolation.
GRID = {
    f"P{i:02}": p
    for i, p in enumerate(
        itertools.product([1.18, 1.35, 1.50], [0, 64], [0, 40], [0, 0.25]), 1
    )
}
CONDITIONS = {
    "clear": (18, 0, 400),
    "small": (12, 0.5, 400),
    "distance": (10, 0.85, 400),
    "bold": (11, 0.7, 700),
}
TRAIN = [
    ("0.36", "0.38"),
    ("1.84", "1.64"),
    ("2.05", "2.06"),
    ("0.17", "0.77"),
    ("3.29", "3.28"),
    ("0.51", "0.57"),
]
TEST = [
    ("0.48", "0.46"),
    ("1.35", "1.85"),
    ("2.01", "2.07"),
    ("0.92", "0.82"),
    ("3.54", "3.64"),
    ("0.23", "0.28"),
    ("0.39", "0.89"),
    ("1.72", "1.12"),
    ("2.56", "2.58"),
    ("0.81", "0.87"),
    ("3.04", "3.09"),
    ("0.63", "0.68"),
]


def design(p, weight):
    if len(p) == 10:
        from shape_digits import adjust
        return adjust(design(p[:6], weight), weight, p[6:])
    scale, gap, tracking, blend, *sign = p
    params = list(DESIGNS["V32"])
    f = make(weight, params)
    params[4], params[2] = scale, blend
    donor = make(weight, params)
    for char in ".0123456789":
        name = f.getBestCmap()[ord(char)]
        g = donor["glyf"][name]
        add = gap if char == "." else tracking
        g.coordinates.translate((add // 2, 0))
        g.recalcBounds(f["glyf"])
        f["glyf"][name] = g
        advance = f["hmtx"][name][0] + add
        assert 0 < g.xMin and g.xMax < advance
        f["hmtx"][name] = advance, g.xMin
    if sign:
        stretch, thickness = sign
        for char in "+−-<>":
            name = f.getBestCmap()[ord(char)]
            g = f["glyf"][name]
            advance = f["hmtx"][name][0]
            cx, cy = advance / 2, (g.yMax + g.yMin) / 2
            for i, (x, y) in enumerate(g.coordinates):
                sy = thickness if char in "−-" else stretch
                g.coordinates[i] = (
                    round(cx + (x - cx) * stretch),
                    round(cy + (y - cy) * sy),
                )
            g.recalcBounds(f["glyf"])
            assert 0 < g.xMin and g.xMax < advance
            f["hmtx"][name] = advance, g.xMin
    return f


@lru_cache(None)
def face(name, params, weight, px):
    if name == "Arial":
        return ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial"
            + (" Bold" if weight == 700 else "")
            + ".ttf",
            px,
        )
    if name == "Inter":
        f = TTFont(FILES / f"inter-latin-{weight}-normal.woff2")
    elif name == "Nova":
        f = TTFont(f"fonts/nova/Nova-{weight}.woff2")
    else:
        f = design(params, weight)
    buf = io.BytesIO()
    f.flavor = None
    f.save(buf)
    return ImageFont.truetype(io.BytesIO(buf.getvalue()), px)


def render(name, params, text, layout, condition):
    size, blur, weight = CONDITIONS[condition]
    parts = [(text, 1)]
    if layout == "Reduced" and "." in text:
        a, b = text.split(".")
        parts = [(a + ".", 1), (b, 0.65)]
    runs = [
        (s, face(name, params, weight, round(4 * size * factor))) for s, factor in parts
    ]
    w = sum(font.getlength(s) for s, font in runs)
    width, height = max(72, int(w / 4) + 14), size + 10
    im = Image.new("L", (width * 4, height * 4), 246)
    draw = ImageDraw.Draw(im)
    x = (width * 4 - w) / 2
    for s, font in runs:
        draw.text(
            (x, height * 2 + round(1.45 * size)), s, font=font, fill=22, anchor="ls"
        )
        x += font.getlength(s)
    l, t, r, b = im.point(lambda v: 255 if v < 246 else 0).getbbox()
    assert min(l, t, im.width - r, im.height - b) >= 3, text
    im = im.resize((width, height), Image.Resampling.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    scale = min(60 / height, 248 / width)
    field = im.resize(
        (round(width * scale), round(height * scale)), Image.Resampling.BICUBIC
    )
    image = Image.new("RGB", (256, 64), (246,) * 3)
    image.paste(field, ((256 - field.width) // 2, (64 - field.height) // 2))
    return image


def tasks(stage):
    data = json.loads(Path("vision/misreads.json").read_text())
    if stage == "signs":
        for i, (a, b) in enumerate(
            [
                ("−5.0 D", "+5.0 D"),
                ("-7.25", "7.25"),
                ("<19.000", "19000"),
                (">8.6", "<8.6"),
                ("−3.50", "+3.50"),
                ("<0.04", "0.04"),
            ]
        ):
            yield f"sign-{i + 1}", a, b, "Uniform"
        return
    train = stage != "evaluate"
    for i, (a, b) in enumerate(TRAIN if train else TEST):
        for layout in ["Reduced", "Uniform"]:
            yield f"pump-{i + 1}", a, b, layout
    for case in data:
        if case["group"] in (["Development"] if train else ["Transfer", "Physician"]):
            yield case["id"], case["text"], case["misread"], "Uniform"
    if not train:
        for c in json.loads(Path("vision/unseen.json").read_text())[:50]:
            yield c["id"], c["text"], "", "Uniform"


def generate(job):
    name, params, stage = job
    rows = []
    for key, a, b, layout in tasks(stage):
        for cond in CONDITIONS:
            for direction, target, other in [("A", a, b), ("B", b, a)]:
                if not target:
                    continue
                im = render(name, params, target, layout, cond)
                token = hashlib.sha256(im.tobytes()).hexdigest()
                rows.append(
                    (key, layout, cond, direction, target, other, name, token, im)
                )
    return rows


def comparable(text):
    return text.replace("−", "-")


def score(rows):
    wrong = sum(
        comparable(out) != comparable(text)
        for *_, text, alt, font, token, outputs in rows
        for out in outputs
    )
    sub = sum(
        comparable(out) == comparable(alt)
        for *_, text, alt, font, token, outputs in rows
        for out in outputs
        if alt
    )
    return {
        "n": len(rows) * 2,
        "misses": wrong,
        "substitutions": sub,
        "cost": wrong + 4 * sub,
    }


def ranking(stage):
    report = json.loads((OUT / (stage + ".json")).read_text())
    return sorted(
        (v["cost"], k, tuple(report["params"][k]))
        for k, v in report["scores"].items()
        if k not in BASE
    )


def candidates(stage):
    if stage == "search":
        return GRID
    best = ranking("search")
    if stage == "signs":
        params = min(best + ranking("refine"))[2]
        return {
            f"S{i:02}": params + sign
            for i, sign in enumerate(
                [(1, 1), (1, 0.9), (1, 1.2), (1.08, 1.08), (1.12, 1.25), (1.15, 1.4)]
            )
        }
    if stage == "evaluate":
        _, name, params = ranking("signs")[0]
        return {name: params}
    refined = {}
    for _, _, (scale, gap, tracking, blend) in best[:3]:
        for delta in [-0.06, 0.06]:
            for dg, dt in [(32, 0), (0, 20), (32, 20)]:
                p = (round(scale + delta, 2), gap + dg, tracking + dt, blend)
                if p not in refined.values():
                    refined[f"R{len(refined) + 1:02}"] = p
    return refined


def main(stage):
    OUT.mkdir(exist_ok=True, parents=True)
    TEMP.mkdir(exist_ok=True, parents=True)
    designs = candidates(stage)
    names = (BASE if stage in ["search", "evaluate"] else []) + list(designs)
    with ProcessPoolExecutor(max_workers=12) as pool:
        batches = list(pool.map(generate, [(n, designs.get(n), stage) for n in names]))
    from crop_reads import PROMPT, infer, reads

    crops, rows = {}, []
    for batch in batches:
        for *row, im in batch:
            crops[row[-1]] = im
            rows.append(row)
    files = [
        TEMP / (hashlib.sha256(PROMPT.encode()).hexdigest()[:10] + m + ".jsonl")
        for m in ["08", "2"]
    ]
    infer(crops, files["--2b" in sys.argv])
    outputs = [reads(p) for p in files]
    if not all(crops.keys() <= d.keys() for d in outputs):
        print("Waiting for other model")
        return
    for row in rows:
        row.append([d[row[-1]] for d in outputs])
    scores = {n: score([r for r in rows if r[6] == n]) for n in names}
    print(sorted((v["cost"], k, v) for k, v in scores.items())[:6])
    (OUT / (stage + ".json")).write_text(
        json.dumps(
            {"params": designs, "scores": scores, "rows": rows}, separators=(",", ":")
        )
        + "\n"
    )


if __name__ == "__main__":
    main(sys.argv[1])
