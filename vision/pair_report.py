"""Audit each alternative, report paired variability and package the scored PNG fields."""

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from pair_climb import BASE, stats
from pair_data import CONDITIONS, OUT, ROOT, identity, splits
from PIL import Image

labels = BASE + ["Trial"]
models = ["cnn", "qwen", "logit"]


def load(stem):
    return json.loads((OUT / (stem + ".json")).read_text())


def metrics(rows, model):
    x = np.array([r[model] for r in rows])
    return stats(x)


def paired(rows, m):
    p = np.array([[r[m] for r in rows if r["font"] == n] for n in ("Trial", "Inter")])
    z = (
        (np.log(np.maximum(p[0], 1e-8)) - np.log(np.maximum(p[1], 1e-8)))
        .reshape(-1, 8)
        .mean(1)
    )
    sample = np.random.default_rng(421).choice(z, size=(10000, len(z))).mean(1)
    return {
        "mean": float(z.mean()),
        "interval": np.quantile(sample, [0.025, 0.975]).tolist(),
        "wins": int(((p[0] > 0.5) & (p[1] <= 0.5)).sum()),
        "losses": int(((p[1] > 0.5) & (p[0] <= 0.5)).sum()),
    }


def main():
    rows = load("scores")
    q = load("qwen")
    n = len(rows) // 32
    assert len(rows) == n * 32 and len(q) == len(rows) + n
    questions = json.loads((ROOT / "q.json").read_text())
    assert len(questions) == len(q)
    for task, r, y in zip(questions[: len(rows)], rows, q[: len(rows)], strict=True):
        assert task["image"] == str(ROOT / r["image"]) and (task["a"], task["b"]) == (
            r["text"],
            r["alternative"],
        )
        im = Image.open(task["image"])
        assert im.size == (256, 64) and im.convert("L").getextrema()[0] < 220
        r.update(
            ab=y["ab"],
            ba=y["ba"],
            qwen=y["p_a"],
            flip=(y["ab"] > 0.5) != (y["ba"] > 0.5),
            blank=q[len(rows) + r["index"]]["p_a"],
            sha256=hashlib.sha256(Path(task["image"]).read_bytes()).hexdigest(),
        )
        if r["reverse"]:
            r["blank"] = 1 - r["blank"]
        for k in models + ["blank", "ab", "ba"]:
            assert 0 <= r[k] <= 1
    seen = set()
    for name, vals in splits().items():
        terms = {identity(t) for v in vals for t in v[:2]}
        assert not terms & seen
        seen.update(terms)
    groups = defaultdict(dict)
    for r in rows:
        key = (r["index"], r["condition"], r["reverse"])
        assert r["font"] not in groups[key]
        groups[key][r["font"]] = r
    for (i, c, rev), g in groups.items():
        assert list(g) == labels
        assert len({r["text"] for r in g.values()}) == 1
        for name, r in g.items():
            assert r["alternative"] == groups[i, c, not rev][name]["text"]
    summary = {"repeat": load("repeat")}
    held = [r for r in rows if r["index"] >= 3]
    for name, group in [
        ("reserved", held),
        ("reports", [r for r in rows if r["index"] < 3 and not r["reverse"]]),
        ("reverse", [r for r in rows if r["index"] < 3 and r["reverse"]]),
    ]:
        summary[name] = {}
        for f in labels:
            items = [r for r in group if r["font"] == f]
            summary[name][f] = {m: metrics(items, m) for m in models}
            summary[name][f]["flips"] = sum(r["flip"] for r in items)
    summary["paired"] = {m: paired(held, m) for m in models}
    summary["blank"] = {
        "mean": float(np.mean([abs(a["p_a"] - 0.5) for a in q[len(rows) :]])),
        "extreme": sum(abs(a["p_a"] - 0.5) > 0.4 for a in q[len(rows) :]),
    }
    summary.update(
        pairs=n - 3,
        designs=len(load("search")),
        winner=load("selection")[0],
        model=load("model"),
    )
    for name in ("reserved", "reports"):
        for f, r in summary[name].items():
            print(
                name,
                f,
                [(k, r[k]["correct"], round(r[k]["logloss"], 4)) for k in models],
                r["flips"],
            )
    print(summary["paired"], summary["blank"])
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (OUT / "decisions.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    report = {
        "summary": summary,
        "conditions": CONDITIONS,
        "groups": list(groups.values()),
    }
    with ZipFile(OUT / "fields.zip", "w", ZIP_DEFLATED) as z:
        z.writestr("decisions.json", json.dumps(report, separators=(",", ":")))
        for row in rows:
            z.write(ROOT / row["image"], row["image"])
        z.write(OUT / "decisions.csv", "decisions.csv")


if __name__ == "__main__":
    main()
