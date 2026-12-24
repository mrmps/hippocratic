"""Repeat the reduced-fraction rows with identical text and noise at full fraction height."""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from pair_climb import score_images
from pair_data import CONDITIONS, sample
from shape_eval import fonts
from shape_ocr import infer
from shape_search import DEST, reader
from shape_select import norm


def render(task):
    name, rows = task
    return np.stack(
        [
            sample(
                name,
                r["text"],
                r["alternative"],
                False,
                CONDITIONS[r["condition"]],
                81931 + 99 * r["index"] + r["condition"],
            )
            for r in rows
        ]
    )


def main():
    data = json.loads((DEST / "reads.json").read_text())
    m, t = reader()
    results = {}
    with ProcessPoolExecutor(6) as pool:
        for name, p in fonts().items():
            group = [r for r in data if r["font"] == name and r["reduced"]]
            x = render((p, group))
            probs = score_images(m, t, x)
            texts = [
                s
                for batch in pool.map(infer, np.array_split(x[:, 0], 8))
                for s in batch
            ]
            for row, pr, s in zip(group, probs, texts, strict=True):
                row.update(full_cnn=float(pr), full_ocr=s)
            results[name] = group
            print(
                name,
                [
                    (
                        key,
                        sum(r[key + "cnn"] <= 0.5 for r in group),
                        sum(norm(r[key + "ocr"]) != r["text"] for r in group),
                    )
                    for key in ["", "full_"]
                ],
            )
    (DEST / "layout.json").write_text(json.dumps(results))


if __name__ == "__main__":
    main()
