"""Audit numeric tokens independently and check Precision at new raster offsets."""

import csv
import json
import re
import sys

from shared_audit import read_outputs, safe
from shared_holdout import params
from shared_run import ROOT, e, render


def number(s):
    token = re.match(r"^[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?![0-9.,])", s)
    return token[0] if token else None


def prepare(rows):
    checks = []
    p = tuple(e.read(ROOT / "single.json")[0]["p"])
    primary = read_outputs()
    for r in rows:
        crops = r["crops"]
        t = number(r["text"])
        if not t:
            continue
        a = crops["compact"]
        for f, b in crops.items():
            if f in ["compact", "precision", "lead"]:
                continue
            if any(number(m[a]) == t != number(m[b]) for m in primary.values()):
                checks.append(
                    {
                        "seed": r["seed"],
                        "font": f,
                        "phase": 0,
                        "crops": {"compact": a, "other": b},
                    }
                )
        for design, shape in [("precision", p), ("lead", params("lead-lock"))]:
            if design == "lead" and not r["text"].startswith("1."):
                continue
            if design == "precision" and not (
                "1." in r["text"] and len(r["text"].split(".")[1].split()[0]) == 1
            ):
                continue
            for phase in range(5):
                new = dict(r, seed=r["seed"] + phase * 2000000)
                a, b = render(new, "compact"), render(new, shape)
                if not phase:
                    assert a == crops["compact"] and b == crops[design]
                checks.append(
                    {
                        "seed": r["seed"],
                        "font": design,
                        "phase": phase,
                        "crops": {"compact": a, "other": b},
                    }
                )
    (ROOT / "review.json").write_text(json.dumps(checks))
    print(len(checks), "review pairs")


def report(rows):
    primary = read_outputs()
    replay = read_outputs("review-")
    cases = {r["seed"]: r for r in rows}
    with open("public/numeric-audit.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            [
                "seed",
                "panel",
                "font",
                "model",
                "size",
                "phase",
                "truth",
                "compact",
                "other",
                "compactReplay",
                "otherReplay",
                "numericLoss",
                "numericGain",
                "exactLoss",
                "exactGain",
                "numericLossReplayed",
                "exactLossReplayed",
                "exactGainReplayed",
            ]
        )
        for c in e.read(ROOT / "review.json"):
            r = cases[c["seed"]]
            a, b = c["crops"]["compact"], c["crops"]["other"]
            for m in replay:
                first = primary[m] if not c["phase"] else replay[m]
                x, y = first[a], first[b]
                u, v = replay[m][a], replay[m][b]
                t = r["text"]
                n = number(t)
                loss = number(x) == n != number(y)
                if not loss and c["font"] not in ("precision", "lead"):
                    continue
                writer.writerow(
                    [
                        r["seed"],
                        r["kind"],
                        c["font"],
                        m,
                        r["size"],
                        c["phase"],
                        safe(t),
                        safe(x),
                        safe(y),
                        safe(u),
                        safe(v),
                        int(loss),
                        int(number(y) == n != number(x)),
                        int(x == t != y),
                        int(y == t != x),
                        int(number(u) == n != number(v)),
                        int(u == t != v),
                        int(v == t != u),
                    ]
                )


if __name__ == "__main__":
    rows = e.read(ROOT / "both.json")
    (prepare if sys.argv[1] == "prepare" else report)(rows)
