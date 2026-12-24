"""Additional G02 sensitivity check after seeing the 9 px OCR floor. New values, fixed font."""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from pair_climb import score_images
from pair_data import sample
from shape_eval import fonts
from shape_ocr import infer
from shape_search import DEST, LABEL, corpus, reader
from shape_select import norm


def batch(task):
    name, p, group = task
    records = []
    images = []
    for i, (a, b, red) in group:
        for w in [400, 700]:
            for s, alt in [(a, b), (b, a)]:
                records.append(
                    {
                        "index": i,
                        "font": name,
                        "weight": w,
                        "text": s,
                        "alternative": alt,
                        "reduced": red,
                    }
                )
                images.append(sample(p, s, alt, red, (10, 0.65, w, 5), 368920 + i))
    x = np.stack(images)
    for row, y in zip(records, infer(x[:, 0]), strict=True):
        row["ocr"] = y
    return records, x


if __name__ == "__main__":
    assert LABEL == "G02"
    groups = corpus(extra=True)
    assert groups["fresh"] == [
        tuple(x) for x in json.loads((DEST / "cases.json").read_text())["fresh"]
    ]
    pairs = list(enumerate(groups["extra"]))
    tasks = [
        (name, p, pairs[i : i + 16])
        for name, p in fonts().items()
        if name in ("Inter", "G02", "Control")
        for i in range(0, len(pairs), 16)
    ]
    m, t = reader()
    rows = []
    with ProcessPoolExecutor(12) as pool:
        for chunk, x in pool.map(batch, tasks):
            for row, pr in zip(chunk, score_images(m, t, x), strict=True):
                row["cnn"] = float(pr)
            rows.extend(chunk)
    (DEST / "replication.json").write_text(json.dumps(rows))
    for name in ["Inter", "G02", "Control"]:
        g = [r for r in rows if r["font"] == name]
        print(
            name,
            len(g),
            sum(r["cnn"] <= 0.5 for r in g),
            sum(norm(r["ocr"]) != norm(r["text"]) for r in g),
            sum(not r["ocr"] for r in g),
        )
