"""Select from two generations of Qwen development scores before scoring the shared panel."""

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import shared_precision
from shared_climb import RANGES, build
from shared_run import IM, ROOT, e, render


def develop(p):
    return [render(r, tuple(p) if p else "compact") for r in devcases()]


def devcases():
    texts = ["1.8", "1.8", "1.8", "1.8", "1.8", "1.8", "1.8", "1.8"]
    texts += [
        r["text"]
        for r in e.read(Path("public/decimals.json"))["trials"]
        if r["kind"] in ("fresh", "confirm", "validate")
        and r["size"] == 7
        and "1." in r["text"]
    ]
    return [
        {"text": t, "size": size, "seed": 800000 + j * 100 + i}
        for j, size in enumerate([7, 8, 7])
        for i, t in enumerate(texts)
    ]


def stage(choices):
    IM.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(12) as pool:
        columns = list(pool.map(develop, [None] + choices))
    rows = [
        dict(r, crops=dict(enumerate(items)))
        for r, items in zip(devcases(), zip(*columns, strict=True), strict=True)
    ]
    (ROOT / "choices.json").write_text(json.dumps(choices))
    (ROOT / "additional.json").write_text(json.dumps(rows))
    print(len(rows), len(choices), len({k for row in columns for k in row}))


def score(single=False):
    choices = e.read(ROOT / "choices.json")
    rows = e.read(ROOT / "additional.json")
    assert [r["text"] for r in rows] == [r["text"] for r in devcases()]
    predictions = [
        dict(map(json.loads, (ROOT / (m + ".jsonl")).read_text().splitlines()))
        for m in e.MODELS
    ]
    ranking = []
    for j, p in enumerate(choices, 1):
        wins, losses, swaps = [], [], []
        for model in predictions:
            w = l = s = 0
            for r in rows:
                truth = r["text"]
                if single and shared_precision.encode(truth, p) == truth:
                    continue
                a, b = [model[r["crops"][k]] for k in ("0", str(j))]
                w += int(a != truth == b)
                l += int(a == truth != b)
                s += int(a != b == truth.replace(".", ""))
            wins.append(w)
            losses.append(l)
            swaps.append(s)
        ranking.append({"p": p, "wins": wins, "losses": losses, "newDrop": swaps})
    return sorted(
        ranking,
        key=lambda x: (
            min(x["wins"]) == 0,
            sum(x["losses"]),
            sum(x["newDrop"]),
            -min(x["wins"]),
            -sum(x["wins"]),
            sum(i * i for i in x["p"]),
        ),
    )


def mutate(ranked):
    rng = random.Random(45510)
    pool = [r["p"] for r in ranked[:4]]
    choices = [r["p"] for r in ranked]
    for shift in (0, 16, 32, 64, 96, 128):
        for offset, lift in [(0, 0), (16, 0), (0, 16), (32, 32), (16, 48)]:
            child = [shift, 0, 0, offset, 0, 0, lift]
            if any(child) and child not in choices:
                choices.append(child)
    while len(choices) < 96:
        a, b = rng.sample(pool, 2)
        child = [
            rng.choice([x, y]) if rng.random() < 0.8 else rng.choice(span)
            for x, y, span in zip(a, b, RANGES)
        ]
        if child not in choices:
            try:
                build(tuple(child), 400)
                build(tuple(child), 700)
            except AssertionError:
                continue
            choices.append(child)
    return choices


if __name__ == "__main__":
    if sys.argv[1] == "start":
        stage(e.read(Path(".cache/shared_climb.json"))["finalists"])
    elif sys.argv[1] == "mutate":
        stage(mutate(score()))
    elif sys.argv[1] == "lock":
        single = score(True)
        single_path = ROOT / "single.json"
        if single_path.exists():
            assert single == e.read(single_path)
        single_path.write_text(json.dumps(single))
        print("Single decimal", single[:2], flush=True)
        q = tuple(single[0]["p"])
        ranked = score()
        print(ranked[:3])
        file = ROOT / "locked.json"
        if file.exists():
            assert ranked == e.read(file)
        file.write_text(json.dumps(ranked))
        p = tuple(ranked[0]["p"])
        rows = e.read(ROOT / "base.json")
        for r in rows:
            key = render(r, p) if "1." in r["text"] else r["crops"]["compact"]
            r["crops"]["challenger"] = key
            r["crops"]["precision"] = (
                render(r, q)
                if shared_precision.encode(r["text"], q) != r["text"]
                else r["crops"]["compact"]
            )
        (ROOT / "additional.json").write_text(json.dumps(rows))
