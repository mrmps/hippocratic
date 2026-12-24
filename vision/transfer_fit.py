"""Check the exported masters against the existing scene boundaries."""

import asyncio
import shutil

from misread_fit import WEB, main
from PIL import Image, ImageDraw
from transfer import LABEL, OUT, TMP, font

folder = WEB / LABEL.lower()
folder.mkdir(exist_ok=True)
for w in [400, 700]:
    shutil.copy(TMP / f"trial-{w}.woff2", folder)
sheet = Image.new("RGB", (1100, 720), "white")
d = ImageDraw.Draw(sheet)
for i, (name, f) in enumerate(
    [("Inter", "Inter"), ("Hippocratic G02", "G02"), ("Hippocratic " + LABEL, TMP)]
):
    y = i * 240
    d.text(
        (28, y + 10),
        name,
        font=font("Inter", 700).font_variant(size=20),
        fill="#315268",
    )
    for top, w, px, s in [
        (43, 400, 52, "I85   185   I11   111   ID   IV   50.1   501"),
        (
            116,
            700,
            30,
            "XY I40.00 AX     ILI     III     II     1.71     7.11     .1     0.1     4.5 mg",
        ),
        (
            177,
            400,
            18,
            "Infusion rate   50.1 mL/hr     •     Insulin     •     Patient ID 171161     •     INR 1.7     •     12:15",
        ),
    ]:
        d.text((28, y + top), s, fill="#182226", font=font(f, w).font_variant(size=px))
sheet.save(OUT / "specimen.png")
asyncio.run(main(LABEL.lower(), OUT))
