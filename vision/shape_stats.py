"""Paired differences with 95% intervals clustered by fresh numeric pair."""

import json

import numpy as np
from shape_search import DEST, LABEL
from shape_select import norm


def error(row, reader):
    q = row.get("qwen")
    if reader == "substitution":
        return bool(row["ocr"]) and norm(row["ocr"]) != norm(row["text"])
    if reader == "empty":
        return not row["ocr"]
    if reader == "ocr":
        return norm(row["ocr"]) != norm(row["text"])
    if reader == "cnn":
        return row["cnn"] <= 0.5
    if reader == "qwen":
        return q["p_a"] <= 0.5
    if reader == "flip":
        return (q["ab"] > 0.5) != (q["ba"] > 0.5)
    return min(q["ab"], q["ba"]) <= 0.5


def compare(base, trial, reader):
    a, b = (
        [
            r
            for r in rows
            if reader in ("ocr", "cnn", "empty", "substitution") or r["qwen"]
        ]
        for rows in (base, trial)
    )
    if not b:
        return None
    assert [(r["text"], r["condition"]) for r in a] == [
        (r["text"], r["condition"]) for r in b
    ]
    x, y = (np.array([int(error(r, reader)) for r in rows]) for rows in (a, b))
    delta = x - y
    n = len({r["index"] for r in b})
    mean = delta.reshape(n, -1).mean(1)
    ci = np.quantile(
        np.random.default_rng(215).choice(mean, (10000, n)).mean(1), [0.025, 0.975]
    )
    return {
        "n": len(x),
        "baseline": int(x.sum()),
        "trial": int(y.sum()),
        "wins": int(sum(delta > 0)),
        "losses": int(sum(delta < 0)),
        "gain_pp": round(100 * delta.mean(), 2),
        "interval_pp": list((100 * ci).round(2)),
    }


def main():
    rows = json.loads((DEST / "reads.json").read_text())
    assert len(rows) == 5240 and len({r["image"] for r in rows}) == 5240
    report = {}
    for name, test in [
        ("fresh", lambda r: r["index"] < 128),
        ("anchors", lambda r: r["index"] >= 128),
        ("fraction", lambda r: r["reduced"]),
        ("full digits", lambda r: r["index"] < 128 and r["index"] % 8 in (2, 3)),
        ("signs", lambda r: r["index"] < 128 and r["index"] % 8 > 4),
        ("decimal", lambda r: r["index"] < 128 and r["index"] % 8 == 4),
    ] + [
        (str(i), lambda r, i=i: r["index"] < 128 and r["condition"] == i)
        for i in range(4)
    ]:
        group = {
            f: [r for r in rows if r["font"] == f and test(r)]
            for f in ["Inter", LABEL, "Control", "Arial", "D01"]
        }
        report[name] = {
            f: {
                k: compare(group["Inter"], v, k)
                for k in [
                    "cnn",
                    "ocr",
                    "empty",
                    "substitution",
                    "qwen",
                    "unstable_or_wrong",
                    "flip",
                ]
            }
            for f, v in group.items()
            if f != "Inter"
        }
        report[name][LABEL + " vs Control"] = {
            k: compare(group["Control"], group[LABEL], k)
            for k in [
                "cnn",
                "ocr",
                "empty",
                "substitution",
                "qwen",
                "unstable_or_wrong",
                "flip",
            ]
        }
        print(
            name,
            [
                (k, r["baseline"], r["trial"])
                for k, r in report[name][LABEL].items()
                if r
            ],
        )
    if LABEL == "G02":
        extra = json.loads((DEST / "replication.json").read_text())
        group = {
            f: [r for r in extra if r["font"] == f] for f in ["Inter", "Control", LABEL]
        }
        for r in extra:
            r["condition"] = r["weight"]
        report["replication"] = {
            base: {
                k: compare(group[base], group[LABEL], k)
                for k in ["cnn", "ocr", "empty", "substitution"]
            }
            for base in ["Inter", "Control"]
        }
    (DEST / "stats.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
