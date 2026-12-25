"""Simulate thermal label risks: erased point, merged ink, and cropped text.

Run from the repo root after building Hippocratic with ss01. HarfBuzz shapes the complete text.
The control removes only the period ink above the baseline after shaping, so
underlines and advances cannot earn points. A surviving mark fails isolation
when it touches other ink even diagonally. Each print profile is an illustrative
one-bit simulation, not a calibrated printer, photocopier or human reading test.
"""

import io
import json
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path("dist/lab")
FACES = {
    "Liberation Sans": Path("upstream/LiberationSans-Regular.ttf"),
    "Hippocratic": OUT / "Hippocratic-Regular.ttf",
    "Hippocratic + ss01": OUT / "Hippocratic-Regular.ttf",
}
arial = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
if arial.exists():
    FACES["Arial"] = arial
# FDA reports 648844 and 976225. These are text excerpts, not original labels.
TEXTS = [".10 MG/DAY", "1.7 MMOL/L"]
SCALE = 4
WIDTH_MM = 16


def shape(path, marked):
    face = hb.Font(hb.Face(path.read_bytes()))
    font = TTFont(path)
    runs = {}
    for text in TEXTS:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(face, buf, {"ss01": True} if marked else {})
        run = []
        cursor = 0
        assert [i.cluster for i in buf.glyph_infos] == list(range(len(text)))
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            assert i.codepoint
            # Map final glyphs to private slots in memory for FreeType BASIC.
            slot = 0xE000 + i.codepoint
            assert slot <= 0xF8FF
            font.getBestCmap()[slot] = font.getGlyphName(i.codepoint)
            run.append((chr(slot), cursor + p.x_offset, p.y_offset))
            cursor += p.x_advance
        runs[text] = run
    data = io.BytesIO()
    font.save(data)
    return data.getvalue(), font["head"].unitsPerEm, runs


def render(face, text, dpi, pt):
    data, upem, runs = face
    size = round(pt * dpi / 72 * SCALE)
    font = ImageFont.truetype(
        io.BytesIO(data), size, layout_engine=ImageFont.Layout.BASIC
    )
    width = round(WIDTH_MM * dpi / 25.4)
    height = round(4 * dpi / 25.4)
    base = round(height * 0.73 * SCALE)
    ink = Image.new("L", ((width + height) * SCALE, height * SCALE))
    for i, (glyph, x, y) in enumerate(runs[text]):
        anchor = (
            round(0.5 * dpi / 25.4 * SCALE + x * size / upem),
            base - round(y * size / upem),
        )
        target = Image.new("L", ink.size) if text[i] == "." else ink
        ImageDraw.Draw(target).text(anchor, glyph, font=font, anchor="ls", fill=255)
        if text[i] == ".":
            dot = target
    control = ink.copy()
    control.paste(255, (0, base), dot.crop((0, base, *dot.size)))
    ink.paste(255, mask=dot)
    return width, [
        im.resize((width + height, height), Image.Resampling.BOX)
        for im in (ink, control)
    ]


def thermal(im, profile):
    if profile == "spread":
        im = im.filter(ImageFilter.MaxFilter(3))
    elif profile == "copy":
        im = im.point(lambda v: 255 if v >= 128 else 0).filter(
            ImageFilter.GaussianBlur(0.7)
        )
    return np.asarray(im) >= (150 if profile == "copy" else 128)


def run():
    faces = {
        name: shape(path, name == "Hippocratic + ss01") for name, path in FACES.items()
    }
    rows = []
    profiles = ("clean", "spread", "copy")
    # Same physical scale on the sheet. Pixels are magnified for inspection.
    label = ImageFont.truetype(FACES["Liberation Sans"], 18)
    sheet = Image.new("RGB", (1220, 88 + 94 * len(faces) * 2), "#f1f4f3")
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (24, 12), "6 pt   /   16 mm simulated labels   /   enlarged", "#153732", label
    )
    for j, title in enumerate(("Clean", "1 px ink spread", "Photocopy simulation")):
        draw.text((255 + j * 320, 53), title, "#153732", label)
    for dpi in (203, 300):
        for name, face in faces.items():
            for pt in (5, 6, 7, 8):
                for text in TEXTS:
                    width, pair = render(face, text, dpi, pt)
                    for j, profile in enumerate(profiles):
                        ink, control = [thermal(im, profile) for im in pair]
                        crop = bool(ink[:, width:].any())
                        delta = (ink & ~control)[:, :width]
                        near = Image.fromarray(control.astype("uint8")).filter(
                            ImageFilter.MaxFilter(3)
                        )
                        merges = bool(
                            (delta & np.asarray(near)[:, :width].astype(bool)).any()
                        )
                        pixels = int(delta.sum())
                        rows.append(
                            {
                                "font": name,
                                "text": text,
                                "dpi": dpi,
                                "pt": pt,
                                "profile": profile,
                                "pixels": pixels,
                                "isolated": pixels > 0 and not merges,
                                "clipped": crop,
                            }
                        )
                        if pt == 6 and text == TEXTS[0]:
                            y = 84 + 94 * (
                                list(faces).index(name) + (dpi == 300) * len(faces)
                            )
                            if j == 0:
                                draw.text(
                                    (24, y + 15),
                                    f"{name}\n{dpi} dpi",
                                    "#153732",
                                    label,
                                )
                            sample = Image.fromarray(~ink[:, :width]).resize(
                                (302, 76), Image.Resampling.NEAREST
                            )
                            sheet.paste(sample, (255 + 320 * j, y))
    sheet.save(OUT / "print.png")
    for name in faces:
        group = [r for r in rows if r["font"] == name]
        print(
            name,
            len(group),
            "missing",
            sum(not r["pixels"] for r in group),
            "isolated",
            sum(r["isolated"] for r in group),
            "clipped",
            sum(r["clipped"] for r in group),
        )
    (OUT / "print.json").write_text(
        json.dumps({"width_mm": WIDTH_MM, "rows": rows}, indent=2)
    )

    baseline = [r for r in rows if r["font"] == "Hippocratic"]
    scan = [r for r in rows if r["font"] == "Hippocratic + ss01"]
    assert len(scan) == len(baseline) == 48
    for old, new in zip(baseline, scan):
        assert new["pixels"] > 0, new
        assert not old["isolated"] or new["isolated"], new
        assert old["clipped"] or not new["clipped"], new


if __name__ == "__main__":
    run()
