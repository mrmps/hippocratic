"""Two-stage design search and independent, untouched pair evaluation."""

import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np
from misreads import TEST, TRAIN
from pair_data import ANCHORS, CONDITIONS, OUT, ROOT, identity, sample, splits
from pair_logit import infer
from PIL import Image

BASE = ["Inter", "Nova", "Arial"]


def build(task):
    name, pairs, seed = task
    return np.stack(
        [
            sample(name, s, alt, red, cond, seed + i * 99 + j)
            for i, (a, b, red) in enumerate(pairs)
            for j, cond in enumerate(CONDITIONS)
            for s, alt in [(a, b), (b, a)]
        ]
    )


def stats(prob):
    prob = np.clip(prob, 1e-8, 1 - 1e-8)
    return {
        "n": len(prob),
        "correct": int((prob > 0.5).sum()),
        "ties": int((prob == 0.5).sum()),
        "logloss": float(-np.log(prob).mean()),
        "brier": float(((1 - prob) ** 2).mean()),
        "mean": float(prob.mean()),
        "ambiguous": int((np.abs(prob - 0.5) < 0.1).sum()),
    }


def score_images(model, t, x):
    from pair_train import logits, tensor

    z = logits(model, tensor(x)) / t
    return 1 / (1 + np.exp(-np.clip(z, -40, 40)))


def cost(x, cnn):
    # Protect ordinary and bold text, and penalize excessive geometric changes.
    period, gap, track, mix, extent, height = x
    price = (
        0.002 * ((period - 1.18) / 0.35) ** 2
        + 0.002 * (gap / 96) ** 2
        + 0.004 * (track / 60) ** 2
        + 0.002 * (mix / 0.3) ** 2
        + 0.002 * ((extent - 1) / 0.15) ** 2
        + 0.002 * ((height - 1) / 0.45) ** 2
    )
    return stats(cnn)["logloss"] + price


def main():
    from pair_train import DEVICE, Reader, torch

    t = json.loads((OUT / "model.json").read_text())["temperature"]
    model = Reader()
    model.load_state_dict(
        torch.load(OUT / "reader.pt", map_location="cpu", weights_only=True)
    )
    model.eval().to(DEVICE)
    groups = splits()
    seen = {identity(v) for row in TEST + TRAIN for v in row}
    hold = [
        row for row in groups["hold"] if all(identity(v) not in seen for v in row[:2])
    ]
    scores = []
    trials = list(
        product([1.18, 1.36, 1.5], [0, 64], [0, 36], [0, 0.25], [1, 1.12], [1.0, 1.32])
    )
    with ProcessPoolExecutor(12) as pool:
        for stage in [1, 2]:
            results = pool.map(build, [(p, groups["climb"], 512) for p in trials])
            for i, (p, x) in enumerate(zip(trials, results, strict=True)):
                cnn = score_images(model, t, x)
                scores.append(
                    dict(stage=stage, params=p, cost=cost(p, cnn), **stats(cnn))
                )
                if i % 24 == 0:
                    print("round", stage, i, flush=True)
            scores.sort(key=lambda r: r["cost"])
            print(scores[:2], flush=True)
            explored = {r["params"] for r in scores}
            trials = []
            for r in scores[:5]:
                for i, step in enumerate([0.06, 24, 16, 0.09, 0.04, 0.1]):
                    for sign in [-1, 1]:
                        p = list(r["params"])
                        p[i] = round(p[i] + step * sign, 2)
                        if (
                            not [1.1, 0, 0, 0, 1, 1][i]
                            <= p[i]
                            <= [1.56, 96, 56, 0.36, 1.16, 1.42][i]
                        ):
                            continue
                        if tuple(p) not in explored:
                            explored.add(tuple(p))
                            trials.append(tuple(p))
        from pair_rank import choose

        winner = choose(scores, pool, build, groups["climb"])
        (OUT / "search.json").write_text(json.dumps(scores, indent=2))
        labels = BASE + ["Trial"]
        pairs = ANCHORS + hold
        rows = []
        q = []
        for f, x in zip(
            labels,
            pool.map(build, [(n, pairs, 11379) for n in BASE + [winner]]),
            strict=True,
        ):
            cnn = score_images(model, t, x)
            logit = infer(x)
            if f == "Inter":
                assert (
                    np.max(np.abs(cnn + score_images(model, t, x[:, [0, 2, 1]]) - 1))
                    < 1e-4
                )
                blank = x.copy()
                blank[:, 0] = 0
                for probs in [score_images(model, t, blank), infer(blank)]:
                    assert abs(probs.mean() - 0.5) < 1e-4
            print(f, stats(cnn[24:]), stats(logit[24:]), flush=True)
            for j, (img, c, l) in enumerate(zip(x[:, 0], cnn, logit, strict=True)):
                i = j // 8
                a, b, red = pairs[i]
                if j % 2:
                    a, b = b, a
                path = ROOT / f"{f}-{j}.png"
                image = Image.new("L", (256, 64), 255)
                image.paste(
                    Image.fromarray(255 - img).resize(
                        (246, 56), Image.Resampling.BICUBIC
                    ),
                    (5, 4),
                )
                image.convert("RGB").save(path)
                rows.append(
                    {
                        "font": f,
                        "index": i,
                        "condition": j % 8 // 2,
                        "reverse": bool(j % 2),
                        "reduced": red,
                        "text": a,
                        "alternative": b,
                        "cnn": float(c),
                        "logit": float(l),
                        "image": path.name,
                    }
                )
                q.append({"image": str(path), "a": a, "b": b})
        # Zero-information controls measure answer priors for every pair.
        blank = ROOT / "blank.png"
        Image.new("RGB", (256, 64), "white").save(blank)
        q.extend({"image": str(blank), "a": a, "b": b} for a, b, _ in pairs)
        (OUT / "scores.json").write_text(json.dumps(rows))
        (ROOT / "q.json").write_text(json.dumps(q))


if __name__ == "__main__":
    main()
