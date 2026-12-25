"""Build a separate optical experiment for short numeric fields."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from fontTools.ttLib import TTFont

OUT = Path("paper/HippocraticLabel-Regular.ttf")


def build(path=OUT, advance=569, width=280, height=320):
    f = TTFont("dist/lab/Hippocratic-Regular.ttf", recalcTimestamp=False)
    for n in f["name"].names:
        value = {
            1: "Hippocratic Label",
            3: "Hippocratic Label 0.105 Regular",
            4: "Hippocratic Label Regular",
            5: "Version 0.105",
            6: "HippocraticLabel-Regular",
        }.get(n.nameID)
        if value:
            n.string = value.encode(n.getEncoding())
    f["head"].fontRevision = 0.105
    left = (advance - width) // 2
    for name in ("period", "period.scan"):
        glyph = f["glyf"][name]
        for i, (x, y) in enumerate(glyph.coordinates):
            if y < 0:
                glyph.coordinates[i] = (advance if x else 0, y)
            else:
                glyph.coordinates[i] = (
                    left
                    + {139: 0, 183: width // 5, 385: width - width // 5, 429: width}[x],
                    {0: 0, 44: height // 5, 278: height - height // 5, 322: height}[y],
                )
        f["hmtx"][name] = advance, left if name == "period" else 0
    f.save(path)


if __name__ == "__main__":
    build()
    with ZipFile("paper/HippocraticLabel.zip", "w", ZIP_DEFLATED) as z:
        z.write(OUT, OUT.name)
        z.write("fonts/OFL.txt", "OFL.txt")
