"""Package experimental upright masters and produce a blinded, matched-size specimen."""

import asyncio
import json
import random
from zipfile import ZIP_DEFLATED, ZipFile

from misread_fit import WEB, main
from misread_report import trial_fonts
from pair_data import face
from PIL import Image, ImageDraw
from shape_eval import DEST, LABEL, TMP, fonts

folder = WEB / LABEL.lower()
folder.mkdir(exist_ok=True)
names = fonts()
trial_fonts(LABEL, names[LABEL], folder)
order = ["Inter", LABEL, "Control"]
random.Random(2837 if LABEL == "G01" else 804).shuffle(order)
im = Image.new("RGB", (1110, 920), "white")
draw = ImageDraw.Draw(im)
for i, name in enumerate(order):
    y = 305 * i
    draw.text(
        (20, y + 18),
        "ABC"[i],
        fill="#535353",
        font=face("Arial", 700).font_variant(size=23),
    )
    for off, size, w, s in [
        (5, 60, 400, "0123456789   −4.0   +4.0   <75.000"),
        (88, 49, 700, "0123456789   6.89   1.73   3.58   −2.00 D"),
        (
            166,
            23,
            400,
            "Patient ID 013768   •   Lens power −4.0 D   •   Right eye   •   09:45",
        ),
        (
            213,
            17,
            700,
            "Results    56.38    56.88    56.68    56.08     |     Sample 10037     |     12:35",
        ),
        (
            252,
            14,
            400,
            "Observation    1.15   1.17   7.15   7.17      0.36   0.38     3.59   3.69     <75.000    75000",
        ),
    ]:
        draw.text(
            (65, y + off),
            s,
            font=face(names[name], w).font_variant(size=size),
            fill="#13171a",
        )
im.save(DEST / "blind.png")
(TMP / "key.json").write_text(json.dumps(order))
asyncio.run(main(LABEL.lower(), DEST))
with ZipFile(DEST / (LABEL + ".zip"), "w", ZIP_DEFLATED) as z:
    for w in [400, 700]:
        z.write(folder / f"trial-{w}.woff2", f"HippocraticTrial{LABEL}-{w}.woff2")
    z.write("fonts/nova/OFL.txt", "OFL.txt")
    for file in ["fit.json", "selection.json", "blind.png"]:
        z.write(DEST / file, file)
