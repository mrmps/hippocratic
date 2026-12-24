"""Sensitivity check. Rerun complete matched comparisons, never overwrite primary readings."""

import hashlib
import json
import sys
from pathlib import Path

from crop_reads import PROMPT, infer, reads
from misreads import OUT, TEMP, comparable
from PIL import Image

run = json.loads((OUT / "evaluate.json").read_text())
rows = run["rows"]
keep = {
    tuple(r[:4]) for r in rows if any(comparable(v) != comparable(r[4]) for v in r[8])
}
keep.update(tuple(r[:4]) for r in rows if r[0] in ["lens", "troponin", "printout"])
inputs = {}
lookup = {}
for row in reversed(rows):
    if tuple(row[:4]) not in keep:
        continue
    token = row[7]
    image = Image.open(Path("web/public/misreads") / (token + ".png")).convert("RGB")
    assert hashlib.sha256(image.tobytes()).hexdigest() == token
    padded = Image.new("RGB", (256, 64), (246,) * 3)
    padded.paste(image.resize((240, 60), Image.Resampling.BICUBIC), (8, 2))
    key = hashlib.sha256(PROMPT.encode() + padded.tobytes()).hexdigest()
    inputs[key] = padded
    lookup[token] = key
paths = [TEMP / f"replay-{m}.jsonl" for m in ["08", "2"]]
infer(inputs, paths["--2b" in sys.argv])
pred = [reads(f) for f in paths]
if all(inputs.keys() <= d.keys() for d in pred):
    changes = []
    for row in rows:
        if tuple(row[:4]) not in keep:
            continue
        replay = [d[lookup[row[7]]] for d in pred]
        changes.append(row + [replay])
    flips = sum(
        (comparable(v) == comparable(row[4])) != (comparable(w) == comparable(row[4]))
        for row in changes
        for v, w in zip(row[8], row[9], strict=True)
    )
    result = {
        "comparisons": len(keep),
        "readings": 2 * len(changes),
        "flips": flips,
        "rows": changes,
    }
    print("Verdict changes", flips, "of", 2 * len(changes))
    (OUT / "sensitivity.json").write_text(
        json.dumps(result, separators=(",", ":")) + "\n"
    )
