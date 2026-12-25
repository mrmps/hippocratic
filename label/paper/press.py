"""Run from the repo root after lab/build.py, compare/build.py and paper/label.py."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path.cwd()))
from lab import print as lab

OUT = Path("paper")
DESKTOP = Path("/System/Library/Fonts/Supplemental")
FACES = {"Liberation Sans": lab.FACES["Liberation Sans"]}
for name in ("Arial", "Tahoma", "Verdana"):
    path = DESKTOP / (name + ".ttf")
    if path.exists():
        FACES[name] = path
for name in (
    "Inter",
    "Geist",
    "Atkinson Hyperlegible Next",
    "Source Sans 3",
    "Roboto",
    "Noto Sans",
):
    FACES[name] = Path("dist") / (name.lower().replace(" ", "-") + "-400.ttf")
FACES["Hippocratic"] = lab.FACES["Hippocratic"]
FACES["Hippocratic Label"] = OUT / "HippocraticLabel-Regular.ttf"
REPORTS = [".10 MG/DAY", "1.7 MMOL/L", "31.4", ".1", ".20 UNITS"]
GRID = [f".{i}0 mg" for i in range(10)] + [
    f"{i}.{j} mg" for i, j in product(range(10), repeat=2)
]
lab.TEXTS = REPORTS + GRID
lab.WIDTH_MM = 24


def evaluate(name):
    face = lab.shape(FACES[name], False)
    for text, dpi, pt in product(lab.TEXTS, (203, 300), (5, 6, 7, 8, 5.5, 6.5, 7.5)):
        w, pair = lab.render(face, text, dpi, pt)
        for profile in ("clean", "copy", "spread"):
            ink, rest = [lab.thermal(im, profile) for im in pair]
            assert not ink[:, w:].any(), (name, text, dpi, pt)
            delta = ink & ~rest
            near = Image.fromarray(rest.astype("uint8")).filter(
                ImageFilter.MaxFilter(3)
            )
            result = (
                "gone"
                if not delta.any()
                else "touch"
                if (delta & np.asarray(near)).any()
                else "clear"
            )
            yield (
                name,
                "report" if text in REPORTS else "grid",
                text,
                dpi,
                pt,
                profile,
                result,
                int(delta.sum()),
                int(ink[:, round(16 * dpi / 25.4) :].any()),
            )


def rows(name):
    return list(evaluate(name))


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as pool, (OUT / "print.csv").open("w") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            [
                "font",
                "set",
                "text",
                "dpi",
                "pt",
                "profile",
                "result",
                "pixels",
                "clip16",
            ]
        )
        for batch in pool.map(rows, FACES):
            writer.writerows(batch)
            print(
                batch[0][0],
                *[
                    sum(r[6] == "clear" for r in batch if r[1] == group)
                    for group in ("grid", "report")
                ],
                sum(r[-1] for r in batch),
            )
            if batch[0][0] == "Hippocratic Label":
                print([r for r in batch if r[6] != "clear"][:8])
