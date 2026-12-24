"""Vary the gap after the 1 without changing its ink or either other glyph."""

import io
import json
from functools import cache
from pathlib import Path

import evaluate as e
from fontTools.ttLib import TTFont
from PIL import ImageFont, features

if features.check("raqm"):
    raise RuntimeError("Use Pillow BASIC without RAQM to reproduce this study.")

ROOT = Path(".cache/decimals")
IM = ROOT / "images"


@cache
def gap_face(label, w):
    name, gap = label
    if not gap:
        return e.face(name, w)
    origin = e.face(name, w)[0]
    f = TTFont(io.BytesIO(origin.font_bytes))
    g = f.getBestCmap()[49]
    adv, lsb = f["hmtx"][g]
    f["hmtx"][g] = adv + round(gap * f["head"].unitsPerEm / 64), lsb
    out = io.BytesIO()
    f.save(out)
    return ImageFont.truetype(io.BytesIO(out.getvalue()), 64), set(f.getBestCmap())


def label(rows):
    keys = [x["key"] for x in rows]
    for reader in e.MODELS:
        e.transcribe(reader, keys, ROOT, IM)
        answers = dict(
            map(json.loads, (ROOT / (reader + ".jsonl")).read_text().splitlines())
        )
        for x in rows:
            x[reader] = answers[x["key"]]


if __name__ == "__main__":
    assert e.TRIAL == "compact"
    IM.mkdir(exist_ok=True, parents=True)
    rows = []
    for n, g in [
        ("arial", 0),
        ("arial", -7),
        ("hippocratic", 0),
        ("hippocratic", 7),
        ("inter", 0),
        ("inter", 7),
    ]:
        for i in range(48):
            k = e.render(
                (15000 + i, {"text": "1.8"}, (n, g)),
                views=[(7, 0.95, 400)],
                get_face=gap_face,
                inputs=IM,
                ocr=False,
            )[0][0]
            rows.append({"font": n, "gap": g, "phase": i, "key": k})
    label(rows)
    (ROOT / "gap.json").write_text(json.dumps(rows))
