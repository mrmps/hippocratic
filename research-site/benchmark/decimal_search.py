"""Search Compact .18 outlines, then score the locked choice once on fresh strings."""

import io
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache

import climb
import evaluate as e
from climb import raster
from decimal_ablation import IM, ROOT, label
from decimal_shape import build
from PIL import ImageFont
from shape_ocr import infer

ZERO = (0,) * 8
FRESH = "2b9f36db4a991dbb15eb4b8527cfd492fb585c5b34dde9ba68e800d1c7fc21cc"
SIZES = [(12, 0.45, 400), (8, 0.85, 400), (7, 0.95, 400)]
TRAIN = [
    "1.8",
    ".1",
    "0.6 mg",
    "1.8",
    "1.8",
    "1.8",
    ".1",
    "0.6 mg",
    "1.8",
    "1.8",
    "0.6 mg",
    "1.8",
]


def face(p, w):
    if isinstance(p, str):
        return e.face(p, w)
    return ImageFont.truetype(io.BytesIO(build(p, w)), 64), e.face("hippocratic", w)[1]


def proxy(p):
    ft = face(p, 400)[0]
    climb.VIEWS = [(10, 0.75, 400), (9, 0.8, 400), (8, 0.85, 400)]
    loss = 0
    for i, t in enumerate(
        ["1.8", ".1", "0.6 mg", "1.8", "1.8", "1.8", "2.5 mg", "800 mg", "78", "1.8"]
    ):
        for j in range(3):
            crop = raster(ft, t, 18000 + i, j, 0)
            got = infer([crop], numeric=False)[0]
            loss += (
                int(got != t)
                + int(not got)
                + 3 * int("." in t and got == t.replace(".", ""))
            )
    return loss + sum(x * x for x in p) * 0.15


def search():
    rng = random.Random(278)
    scores = {}
    with ProcessPoolExecutor(12) as pool:
        batch = [ZERO] + [
            tuple(
                rng.choice([-0.75, -0.5, 0, 0.25, 0.5, 0.75, 1])
                if j != 5
                else rng.choice([0, 0, 0.6, 1])
                for j in range(8)
            )
            for _ in range(192)
        ]
        for epoch in range(5):
            batch = list(dict.fromkeys(p for p in batch if p not in scores))
            scores.update(zip(batch, pool.map(proxy, batch), strict=True))
            top = sorted(scores, key=scores.get)[:24]
            print(epoch, len(scores), scores[top[0]], flush=True)
            batch = []
            for _ in range(152):
                a, b = rng.sample(top, 2)
                batch.append(
                    tuple(
                        rng.choice((x, y))
                        if rng.random() < 0.76
                        else rng.choice(
                            [0, 0.5, 1] if j == 5 else [-1, -0.5, 0, 0.5, 1]
                        )
                        for j, (x, y) in enumerate(zip(a, b))
                    )
                )
    choices = [
        ZERO,
        (0, 0, 0, 0, 0, 0, 1, 0),
        (0, 0, 0, 1, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 1, 0),
        (-1, -1, 0, 0, 0, 0, 0, 0),
        (-1, -1, 0, 1, 0, 0, 1, 0),
        (-0.8, -0.8, 0, 0.25, 0.8, 0, 1, -0.8),
        (0, 0, 0, 0.8, 0.6, 0, 1, -0.6),
        (0.35, 0.4, 0.25, 0.8, 0, 0.5, 0.8, 0),
        (1, 1, 0, 1, 0, 0, 1, 0),
        (0, 0, 0, 0, 1, 0, 1, 0),
        (0, 0, 0, 0.5, 0, 1, 1, 0),
        (0, 0, 0, 0, 0, 0, 0, -1),
    ]
    for p in sorted(scores, key=scores.get):
        if min(sum((x - y) ** 2 for x, y in zip(p, q)) for q in choices) > 1:
            choices.append(p)
        if len(choices) == 25:
            break
    (ROOT / "proxy.json").write_text(
        json.dumps({"count": len(scores), "choices": choices})
    )
    return choices


@cache
def cached(p, w):
    return face(p, w)


def dev(choices, trial):
    samples = []
    for i, t in enumerate(TRAIN * (trial + 1)):
        size = 1 if t == ".1" else 2
        if i >= 12 and i % 5 == 0:
            size = 0
        samples.append((t, size))
    if trial:
        samples.extend(
            (t, 1 + i % 2)
            for i, t in enumerate(
                [
                    "2.5 mg",
                    "78",
                    "1.8",
                    ".1",
                    ".4mL",
                    "1.8",
                    "0.6 mg",
                    "19.1",
                    "84%",
                    "800 mg",
                    "50 MG/HR",
                    "60mg",
                ]
            )
        )
    rows = []
    for idx, p in enumerate(choices):
        for i, (t, j) in enumerate(samples):
            key = e.render(
                (20000 + trial * 500 + i, {"text": t}, p),
                views=[SIZES[j]],
                get_face=cached,
                inputs=IM,
                ocr=False,
            )[0][0]
            rows.append({"idx": idx, "text": t, "view": j, "key": key})
    label(rows)
    ranking = []
    for i, p in enumerate(choices):
        losses = []
        for m in e.MODELS:
            loss = 0
            for j, r in enumerate(rows):
                if r["idx"] != i:
                    continue
                s, t = r[m], r["text"]
                loss += (
                    (s != t) * (5 if r["view"] == 0 else 1)
                    + 2 * (trial > 0 and s != t and rows[j % len(samples)][m] == t)
                    + 2 * ("." in t and s == t.replace(".", ""))
                )
            losses.append(loss)
        ranking.append({"p": p, "idx": i, "losses": losses})
    ranking.sort(
        key=lambda x: (sum(x["losses"]), max(x["losses"]), sum(y * y for y in x["p"]))
    )
    (ROOT / f"dev{trial}.json").write_text(
        json.dumps({"ranking": ranking, "rows": rows})
    )
    print(ranking[:3], flush=True)
    return ranking


if __name__ == "__main__":
    assert e.TRIAL == "compact"
    IM.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "search":
        dev(search(), 0)

    if sys.argv[1] == "refine":
        choices = [ZERO] + [
            tuple(x["p"]) for x in e.read(ROOT / "dev0.json")["ranking"][:4]
        ]
        choices.extend(
            [
                ZERO + (1,),
                (0, 0, 0, 0, 0.35, 0, 0, 0, 1),
                (0, 0, 0, 0, 0.7, 0, 0, 0, 1),
                (0.25, 0.25, 0, 0, 0.35, 0, 0, 0, 1),
                (0, 0, 0, 0, 0.5, 0, 0, 0, 0.85),
            ]
        )
        dev(list(dict.fromkeys(choices)), 1)
