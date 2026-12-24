"""Run with dist/pair/env/bin/python. Freeze before independent evaluation."""

import json
import os
import random
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from misreads import TEST, TRAIN
from pair_climb import build, score_images, stats
from pair_data import ANCHORS, OUT, identity, splits

SECOND = os.environ.get("GLYPH_TRIAL", "G01") == "G02"
LABEL = "G02" if SECOND else "G01"
FOLDER = "shape2" if SECOND else "shape"
DEST = Path("artifacts") / FOLDER
TMP = Path("dist") / FOLDER
D01 = (1.18, 64, 52, 0, 1, 1)


def corpus(extra=False):
    rng = random.Random(87129)
    seen = {
        identity(v)
        for group in [*splits().values(), ANCHORS, TRAIN, TEST]
        for row in group
        for v in row[:2]
    }
    for item in json.loads(Path("web/public/writing.json").read_text())["cases"]:
        for key in ["text", "mistakenFor"]:
            seen.update(map(identity, re.findall(r"\d+(?:\.\d+)?", item[key])))
    if SECOND:
        previous = json.loads(Path("artifacts/shape/cases.json").read_text())
        seen.update(
            identity(s) for group in previous.values() for row in group for s in row[:2]
        )
        rng.seed(211989)
    sets = {}
    for name, n in [("dev", 64), ("fresh", 128)] + ([("extra", 256)] if extra else []):
        rows = []
        while len(rows) < n:
            k = len(rows) % 8
            stem = f"{rng.randint(1, 89)}.{rng.randrange(10)}"
            a, b = rng.choice(
                ["68", "89", "17", "35", "38", "56", "02", "69", "13", "48", "06", "49"]
            )
            x = stem + a
            y = stem + b
            if k == 4:
                y = x.replace(".", "")
            if k == 5:
                x, y = "−" + x, "+" + x
            if k == 6:
                x, y = "<" + x, ">" + x
            if k == 7:
                x, y = "-" + x, x
            keys = {identity(x), identity(y)}
            if seen & keys:
                continue
            seen.update(keys)
            rows.append((x, y, k < 2))
        sets[name] = rows
    return sets


def reader():
    from pair_train import DEVICE, Reader, torch

    model = Reader()
    model.load_state_dict(
        torch.load(OUT / "reader.pt", map_location="cpu", weights_only=True)
    )
    return model.eval().to(DEVICE), json.loads((OUT / "model.json").read_text())[
        "temperature"
    ]


def main():
    DEST.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True, parents=True)
    data = corpus()
    (DEST / "cases.json").write_text(json.dumps(data, indent=1))
    m, t = reader()
    rng = random.Random(72334)
    axes = [
        [1.18, 1.3, 1.42],
        [32, 64, 88],
        [28, 52, 68],
        [0, 0.2],
        [1, 1.1],
        [1, 1.22, 1.4],
        *[[0, 0.5, 1] for _ in range(4)],
    ]
    trials = [D01 + (0,) * 4, D01 + (1,) * 4] + [
        tuple(rng.choice(a) for a in axes) for _ in range(158)
    ]
    if SECOND:
        # A stubby foot and squared shoulders lost the first blind review.
        axes[6:] = [[0.5, 0.75, 1], [0.25, 0.75, 1], [0, 0.125, 0.25], [0]]
        axes[2] = [32, 48, 64]
        axes[3] = [0, 0.1]
        trials = list(
            dict.fromkeys(tuple(rng.choice(a) for a in axes) for _ in range(105))
        )
    results = []
    with ProcessPoolExecutor(12) as pool:
        for step in range(3):
            for i, (p, x) in enumerate(
                zip(
                    trials,
                    pool.map(build, [(p, data["dev"], 27433) for p in trials]),
                    strict=True,
                )
            ):
                probs = score_images(m, t, x)
                r = stats(probs)
                penalty = 0.001 * np.mean(np.square(p[6:])) + 0.001 * (p[2] / 68) ** 2
                results.append(
                    dict(
                        step=step,
                        p=p,
                        cost=r["logloss"]
                        + 0.35 * (1 - r["correct"] / len(x))
                        + penalty,
                        **r,
                    )
                )
                if i % 40 == 0:
                    print(step, i, flush=True)
            results.sort(key=lambda r: r["cost"])
            print(results[0], flush=True)
            (DEST / "search.json").write_text(json.dumps(results, indent=1))
            explored = {row["p"] for row in results}
            trials = []
            for row in results[: 4 if SECOND else 6]:
                for j, axis in enumerate(axes):
                    for direction in (-1, 1):
                        p = list(row["p"])
                        p[j] = round(
                            p[j]
                            + direction * (max(axis) - min(axis)) / (2 ** (step + 2)),
                            3,
                        )
                        p[1:3] = map(round, p[1:3])
                        if min(axis) <= p[j] <= max(axis) and tuple(p) not in explored:
                            explored.add(tuple(p))
                            trials.append(tuple(p))


if __name__ == "__main__":
    main()
