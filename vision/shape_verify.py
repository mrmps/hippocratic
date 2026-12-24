"""Replay serialized trials against the complete input manifest, including both directions."""

import io
import json
from concurrent.futures import ProcessPoolExecutor
from zipfile import ZipFile

from pair_climb import build
from pair_data import ANCHORS
from pair_rank import png
from PIL import Image
from shape_eval import DEST, LABEL, TMP, fonts


def replay(task):
    name, p, pairs = task
    if name == LABEL:
        with ZipFile(DEST / (LABEL + ".zip")) as z:
            p = TMP / "replay"
            p.mkdir(exist_ok=True)
            for w in [400, 700]:
                (p / f"trial-{w}.woff2").write_bytes(
                    z.read(f"HippocraticTrial{LABEL}-{w}.woff2")
                )
    x = build((p, pairs, 81931))
    for i, row in enumerate(x):
        path = TMP / f"{name}-{i}.png"
        buf = io.BytesIO()
        buf.name = "crop.png"
        png(row[0], buf)
        assert Image.open(buf).tobytes() == Image.open(path).tobytes(), path
        Image.fromarray(255 - row[0]).save(TMP / "fields" / path.name)
    return len(x)


if __name__ == "__main__":
    (TMP / "fields").mkdir(exist_ok=True)
    pairs = json.loads((DEST / "cases.json").read_text())["fresh"] + ANCHORS
    with ProcessPoolExecutor(5) as pool:
        print(
            sum(pool.map(replay, [(k, v, pairs) for k, v in fonts().items()])),
            "matched inputs",
        )
