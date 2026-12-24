"""Post-selection sensitivity analysis on the same cases. Do not use for selection."""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from pair_climb import BASE, score_images, stats
from pair_data import CONDITIONS, OUT, sample


def regenerate(job):
    f, pairs, seed = job
    batch = []
    for i, (a, b, red) in enumerate(pairs):
        for j, (px, blur, w, noise) in enumerate(CONDITIONS):
            state = seed * 10000 + i * 10 + j
            rng = np.random.default_rng(state)
            scenario = (px, max(0, blur + rng.uniform(-0.1, 0.1)), w, noise)
            for text, alt in [(a, b), (b, a)]:
                batch.append(sample(f, text, alt, red, scenario, state))
    return np.stack(batch)


def run():
    from pair_train import DEVICE, Reader, torch

    model = Reader()
    model.load_state_dict(
        torch.load(OUT / "reader.pt", map_location="cpu", weights_only=True)
    )
    model.eval().to(DEVICE)
    temp = json.loads((OUT / "model.json").read_text())["temperature"]
    params = tuple(json.loads((OUT / "selection.json").read_text())[0]["params"])
    rows = json.loads((OUT / "scores.json").read_text())
    pairs = [
        (r["text"], r["alternative"], r["reduced"])
        for r in rows
        if r["font"] == "Inter" and r["condition"] == 0 and not r["reverse"]
    ]
    trials = 16
    with ProcessPoolExecutor(10) as pool:
        jobs = [(f, pairs, i) for i in range(1, trials + 1) for f in BASE + [params]]
        z = np.stack(
            [score_images(model, temp, batch) for batch in pool.map(regenerate, jobs)]
        )
    values = z.reshape(trials, 4, len(pairs), 8)
    names = BASE + ["Trial"]
    report = {}
    for i, f in enumerate(names):
        group = values[:, i, 3:]
        report[f] = {
            "reserved": stats(group.ravel()),
            "anchors": stats(values[:, i, :3, ::2].ravel()),
            "errors": (group <= 0.5).sum((1, 2)).tolist(),
        }
    avg = lambda i: (values[:, i, 3:] <= 0.5).mean((0, 2))
    delta = avg(0) - avg(3)
    samples = np.random.default_rng(7241).choice(delta, (10000, len(delta))).mean(1)
    report["benefit"] = {
        "absolute": float(delta.mean()),
        "interval": np.quantile(samples, [0.025, 0.975]).tolist(),
        "replicates": trials,
    }
    print(report)
    (OUT / "repeat.json").write_text(json.dumps(report, indent=2) + "\n")
    np.savez_compressed(OUT / "repeat.npz", scores=values)


if __name__ == "__main__":
    run()
