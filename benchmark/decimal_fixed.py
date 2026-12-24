"""Paired gap intervention with a common raster and fixed period and eight."""

import hashlib
import json

import evaluate as e
import numpy as np
from decimal_ablation import IM, ROOT
from decimal_geometry import expose, glyphs
from PIL import Image

CACHE = ROOT / "fixed"


def run():
    assert e.TRIAL == "compact"
    CACHE.mkdir(exist_ok=True, parents=True)
    IM.mkdir(exist_ok=True, parents=True)
    rows = []
    for font, gap in (
        ("arial", 0),
        ("arial", -7),
        ("hippocratic", 0),
        ("hippocratic", 7),
    ):
        one, dot, eight = glyphs(font)
        layers = np.maximum(np.asarray(dot), np.asarray(eight))
        ink = np.maximum(layers, np.roll(np.asarray(one), -gap, axis=1))
        # Use the Arial canvas for all conditions. Keep the dot centered at x=101.
        frame = Image.new("L", (202, 100))
        left, _, right, _ = dot.getbbox()
        frame.paste(Image.fromarray(ink), (101 - (left + right) // 2, 0))
        for phase in range(48):
            rng = np.random.default_rng(271828 + (15000 + phase) * 10)
            shift = rng.uniform(-0.48, 0.48, 2)
            noise = rng.normal(0, 3, (11, 22))
            source, _ = expose(frame, shift, noise)
            key = hashlib.sha256(
                source.tobytes() + str(source.size).encode()
            ).hexdigest()[:24]
            source.save(IM / f"{key}.png")
            rows.append({"font": font, "gap": gap, "phase": phase, "key": key})
    keys = [r["key"] for r in rows]
    for reader in e.MODELS:
        e.transcribe(reader, keys, CACHE, IM)
        answers = dict(
            map(json.loads, (CACHE / (reader + ".jsonl")).read_text().splitlines())
        )
        for r in rows:
            r[reader] = answers[r["key"]]
    (ROOT / "fixed.json").write_text(json.dumps(rows) + "\n")


if __name__ == "__main__":
    run()
