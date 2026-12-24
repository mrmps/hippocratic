"""Frozen, direction-balanced synthetic panel plus a separate incident panel."""

import hashlib
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image
from transfer import LABEL, ORIGINAL, OUT, SECOND, TMP, crops, infer, master

FONTS = ["Inter", LABEL, "G02", "Arial"]


def synthetic():
    r = random.Random(824720)
    seen = {x for item in ORIGINAL for x in [item["text"], item["misread"]]}
    rows = []
    for kind in ["CT marker", "Decimal"]:
        while sum(row["kind"] == kind for row in rows) < 32:
            n = str(r.randrange(10, 99))
            if kind == "CT marker":
                a, b = "I" + n, "1" + n
            else:
                a = str(r.randrange(1, 30)) + "." + str(r.randrange(1, 10))
                b = a.replace(".", "")
            if {a, b} & seen:
                continue
            rows.append({"text": a, "misread": b, "kind": kind})
            seen.update([a, b])
    return rows


def context():
    # The report quotes XY I40.00 AX. Other locations and all reversals are simulated.
    positions = random.Random(33571).sample(
        [i for i in range(11, 100) if i not in (40, 85)], 31
    )
    return [
        {"text": f"XY I{n}.00 AX", "misread": f"XY 1{n}.00 AX", "kind": "CT context"}
        for n in [40, *positions]
    ]


def pack():
    from misread_report import trial_fonts

    p = json.loads((OUT / "lock.json").read_text())["winner"]["p"]
    trial_fonts(LABEL, p, TMP, master)
    with ZipFile(OUT / (LABEL + ".zip"), "w", ZIP_DEFLATED) as z:
        for w in (400, 700):
            z.write(TMP / f"trial-{w}.woff2", f"HippocraticTrial{LABEL}-{w}.woff2")
        z.write("fonts/nova/OFL.txt", "OFL.txt")
        z.write(OUT / "lock.json", "lock.json")


def job(args):
    i, r, f = args
    rows = []
    a, b = r["text"], r["misread"]
    for rev in [False, True]:
        if rev:
            a, b = b, a
        for j, ink in enumerate(crops(TMP if f == LABEL else f, a, 884923 + i * 17)):
            im = Image.fromarray(255 - ink)
            key = hashlib.sha256(im.tobytes()).hexdigest()
            im.save(TMP / (key + ".png"))
            rows.append(
                {
                    "index": i,
                    "font": f,
                    "reverse": rev,
                    "truth": a,
                    "alternative": b,
                    "view": j,
                    "image": key,
                    "ocr": infer([ink], numeric=False)[0],
                }
            )
    return rows


def run(panel):
    TMP.mkdir(exist_ok=True, parents=True)
    pack()
    assert (panel == "meter") == SECOND
    cases = (
        context()
        if panel == "context"
        else synthetic()
        if panel == "synthetic"
        else json.loads((OUT / "cases.json").read_text())
    )
    if panel in ("context", "synthetic"):
        (OUT / (panel + ".json")).write_text(json.dumps(cases, indent=2))
    with ProcessPoolExecutor(12) as pool:
        rows = [
            r
            for batch in pool.map(
                job, [(i, r, f) for i, r in enumerate(cases) for f in FONTS]
            )
            for r in batch
        ]
    (TMP / (panel + ".json")).write_text(json.dumps(rows))
    print(len(rows))


def vlm(panel):
    from crop_reads import infer as transcribe

    rows = json.loads((TMP / (panel + ".json")).read_text())
    imgs = {}
    for row in rows:
        if row["view"] != 1:
            continue
        key = row["image"]
        im = Image.open(TMP / (key + ".png")).convert("RGB")
        factor = min(248 / im.width, 60 / im.height)
        im = im.resize(
            (round(factor * im.width), round(factor * im.height)),
            Image.Resampling.BICUBIC,
        )
        tile = Image.new("RGB", (256, 64), "white")
        tile.paste(im, ((256 - im.width) // 2, (64 - im.height) // 2))
        imgs[key] = tile
    transcribe(imgs, TMP / ("2b.jsonl" if "--2b" in sys.argv else "08b.jsonl"))


if __name__ == "__main__":
    (vlm if "--vlm" in sys.argv else run)(sys.argv[1])
