"""Use a second, separately trained reader on development crops before locking the design."""

import json
from concurrent.futures import ProcessPoolExecutor

from pair_climb import build
from shape_search import D01, DEST, SECOND


def norm(s):
    return s.replace("−", "-")


def run(task):
    from shape_ocr import infer

    p, pairs = task
    x = build((p, pairs, 27433))
    values = [s for a, b, _ in pairs for _ in range(4) for s in [a, b]]
    reads = infer(x[:, 0])
    return {
        "errors": sum(norm(a) != norm(b) for a, b in zip(reads, values, strict=True)),
        "outputs": reads,
    }


def main():
    rows = json.loads((DEST / "search.json").read_text())
    choices = []
    for row in rows:
        if all(
            sum(abs(x - y) for x, y in zip(row["p"][6:], r["p"][6:]))
            >= (0.23 if SECOND else 0.5)
            for r in choices
        ):
            choices.append(row)
            if len(choices) == (10 if SECOND else 21):
                break
    pairs = json.loads((DEST / "cases.json").read_text())["dev"]
    with ProcessPoolExecutor(12) as pool:
        results = list(
            pool.map(
                run,
                [(tuple(r["p"]), pairs) for r in choices]
                + [(D01, pairs), ("Inter", pairs)],
            )
        )
    for r, score in zip(choices, results):
        score["params"] = r["p"]
        r["ocr_errors"] = score["errors"]
        r["joint"] = r["cost"] + r["ocr_errors"] / len(score["outputs"])
    choices.sort(key=lambda r: r["joint"])
    (DEST / "development.json").write_text(json.dumps(results))
    (DEST / "selection.json").write_text(json.dumps(choices, indent=1))
    print(choices[:2], results[-2]["errors"], results[-1]["errors"])


if __name__ == "__main__":
    main()
