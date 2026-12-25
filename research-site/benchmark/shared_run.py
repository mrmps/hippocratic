"""Render a locked common panel, deduplicate by exact pixels and run both readers."""

import hashlib
import io
import json
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import decimal_pair
import evaluate as e
from fontTools.ttLib import TTFont
from PIL import ImageFont, features

ROOT = Path(".cache/shared")
IM = ROOT / "images"
FONTS = {
    "compact": ("Compact", "compact/Research-400.woff2"),
    "decimal": ("Decimal", "decimal/400.ttf"),
    "pair": ("Pair", "decimal/pair-400.ttf"),
    "inset": ("Inset", "decimal/inset-400.ttf"),
    "contour": ("Contour S3", "contour/400.ttf"),
    "research": ("Research", "Research-400.woff2"),
    "inter": ("Inter", "Inter-400.woff2"),
    "arial": ("Arial", None),
    "lead": ("Lead", "focus/lead-400.ttf"),
    "precision": ("Precision", "focus/precision-400.ttf"),
    "challenger": ("Focus", "focus/400.ttf"),
}
BLUR = {7: 0.95, 8: 0.85, 10: 0.75, 12: 0.45}


def fields():
    path = Path("benchmark/shared_panel.json")
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "680e4b32940a6826deb92609373fbdf380bd2aba921523d2c0f434ee97fcb8e0"
    )
    prior = [
        {
            "id": r["id"],
            "text": r["text"],
            "alternative": r["misread"],
            "source": r["source"],
            "setting": r["setting"],
            "group": r["scene"],
            "kind": "prior",
            "seed": 900000 + 2 * i + j,
            "size": size,
        }
        for i, r in enumerate(e.read(Path("public/readings.json")))
        if not r["systemFont"] and r["category"] == "Reported pair"
        for j, size in enumerate([7, 8])
    ]
    assert len(prior) == 42
    return prior + e.read(path)


@cache
def face(f, w):
    if isinstance(f, tuple):
        import shared_climb

        return shared_climb.simulator(f, w)
    if f in ("pair", "inset"):
        return decimal_pair.simulator(w, 112 if f == "inset" else 0)
    if f == "arial":
        return e.face("arial", w)
    font = TTFont("public/" + FONTS[f][1])
    font.flavor = None
    stream = io.BytesIO()
    font.save(stream)
    return ImageFont.truetype(io.BytesIO(stream.getvalue()), 64), set(
        font.getBestCmap()
    )


def render(r, f):
    t = r["text"]
    if isinstance(f, tuple):
        import shared_climb

        t = shared_climb.encode(t, f)
    elif f in ("pair", "inset"):
        t = t.replace("1.", "\ue001.")
    return e.render(
        (r["seed"], {"text": t}, f),
        views=[(r["size"], BLUR[r["size"]], 400)],
        get_face=face,
        inputs=IM,
        ocr=False,
    )[0][0]


def row(r):
    res = {}
    for f in FONTS:
        if f in ("precision", "challenger", "lead"):
            continue
        res[f] = (
            res["compact"]
            if f in ["pair", "inset"] and "1." not in r["text"]
            else render(r, f)
        )
    return dict(r, crops=res)


if __name__ == "__main__":
    assert not features.check("raqm") and e.TRIAL == "compact"
    IM.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(14) as pool:
        rows = list(pool.map(row, fields(), chunksize=16))
    (ROOT / "base.json").write_text(json.dumps(rows))
    print(len(rows), len({k for r in rows for k in r["crops"].values()}))
