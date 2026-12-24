"""Re-rank finalists on development examples only using a frozen small VLM."""

import json
import subprocess

import numpy as np
from pair_data import OUT, ROOT
from PIL import Image


def png(img, path):
    im = Image.new("L", (256, 64), 255)
    im.paste(
        Image.fromarray(255 - img).resize((246, 56), Image.Resampling.BICUBIC), (5, 4)
    )
    im.convert("RGB").save(path)


def choose(scores, pool, build, pairs):
    choices = scores[:8]
    q = []
    for i, x in enumerate(
        pool.map(build, [(r["params"], pairs[:16], 512) for r in choices])
    ):
        for j, row in enumerate(x):
            if j % 8 // 2 not in [1, 3]:
                continue
            path = ROOT / f"rank-{i}-{j}.png"
            png(row[0], path)
            a, b, _ = pairs[j // 8]
            if j % 2:
                a, b = b, a
            q.append({"image": str(path), "a": a, "b": b})
    (ROOT / "rank.json").write_text(json.dumps(q))
    subprocess.run(
        [
            "dist/vision-env/bin/python",
            "vision/pair_qwen.py",
            str(ROOT / "rank.json"),
            str(OUT / "rank-reads.json"),
        ],
        check=True,
    )
    reads = json.loads((OUT / "rank-reads.json").read_text())
    assert len(reads) == len(q)
    losses = -np.log(
        np.maximum(1e-8, np.array([r["p_a"] for r in reads]).reshape(len(choices), -1))
    ).mean(axis=1)
    selection = [
        dict(**r, qwen_loss=float(loss), joint=float(r["cost"] + loss))
        for r, loss in zip(choices, losses, strict=True)
    ]
    selection.sort(key=lambda r: r["joint"])
    (OUT / "selection.json").write_text(json.dumps(selection, indent=2))
    return selection[0]["params"]
