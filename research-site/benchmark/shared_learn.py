"""Third round. Treat the first panel as development for Lead, confirm separately."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

from shared_audit import read_outputs
from shared_run import ROOT, e, render


def train_rows():
    return [r for r in e.read(ROOT / "additional.json") if r["text"].startswith("1.")]


def column(p):
    return [render(r, tuple(p)) for r in train_rows()]


def generate():
    rows = train_rows()
    choices = e.read(ROOT / "choices.json")
    for dx in [0, 8, 16, 24, 32, 64]:
        for dy in [0, 8, 16, 24, 32]:
            p = [dx, 0, 0, 0, 0, 0, dy]
            if p not in choices and any(p):
                choices.append(p)
    with ProcessPoolExecutor(14) as pool:
        cols = list(pool.map(column, choices))
    groups = [{"crops": dict(enumerate(v))} for v in zip(*cols, strict=True)]
    print(len(choices), len(rows), flush=True)
    (ROOT / "lead-choices.json").write_text(json.dumps(choices))
    (ROOT / "learn.json").write_text(json.dumps(groups))


def lock():
    from shared_review import number

    rows = train_rows()
    choices = e.read(ROOT / "lead-choices.json")
    groups = e.read(ROOT / "learn.json")
    answers = read_outputs()
    ranked = []
    for j, p in enumerate(choices):
        wins = losses = digits = lost = new_drops = prior = 0
        for r, g in zip(rows, groups, strict=True):
            for m in answers.values():
                x = m[r["crops"]["compact"]]
                y = m[g["crops"][str(j)]]
                t = r["text"]
                wins += int(t == y != x)
                losses += int(t == x != y)
                digits += int(number(t) == number(y) != number(x))
                lost += int(number(t) == number(x) != number(y))
                new_drops += int(r["alternative"] == y != x)
                prior += int(r["kind"] == "prior" and t == y != x)
        ranked.append(
            {
                "p": p,
                "wins": wins,
                "losses": losses,
                "numericGains": digits,
                "numericLosses": lost,
                "newSwaps": new_drops,
                "priorWins": prior,
            }
        )
    ranked.sort(
        key=lambda x: (
            x["wins"] == 0,
            x["losses"] + x["numericLosses"],
            x["newSwaps"],
            -x["numericGains"],
            -x["wins"],
            sum(v * v for v in x["p"]),
        )
    )
    print(ranked[:3], flush=True)
    path = ROOT / "lead-lock.json"
    if path.exists():
        assert e.read(path) == ranked
    path.write_text(json.dumps(ranked))


if __name__ == "__main__":
    (generate if sys.argv[1] == "render" else lock)()
