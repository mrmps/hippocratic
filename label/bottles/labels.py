"""Generate one-bit typesetting at final print pitch. Run with Python from the repo root."""

import os
from io import BytesIO
from math import pi
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

OUT = Path("dist/bottles")
OUT.mkdir(parents=True, exist_ok=True)
ARIAL = Path(os.environ.get("ARIAL", "/System/Library/Fonts/Supplemental/Arial.ttf"))
SCAN = Path("dist/lab/Hippocratic-Regular.ttf")
DEMO = ".10 MG/DAY"


def shape(path, enabled):
    face = hb.Font(hb.Face(path.read_bytes()))
    font = TTFont(path)
    buf = hb.Buffer()
    buf.add_str(DEMO)
    buf.guess_segment_properties()
    hb.shape(face, buf, {"ss01": enabled})
    assert [i.cluster for i in buf.glyph_infos] == list(range(len(DEMO)))
    run = []
    advance = 0
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        assert i.codepoint
        slot = 0xE000 + i.codepoint
        font.getBestCmap()[slot] = font.getGlyphName(i.codepoint)
        run.append((chr(slot), advance + p.x_offset, p.y_offset))
        advance += p.x_advance
    fp = BytesIO()
    font.save(fp)
    return fp.getvalue(), font["head"].unitsPerEm, run, advance


def texture(dpi, face=None):
    px = dpi / 25.4
    w, h = round(20 * pi * px), round(18 * px)
    paper, teal, ink = "#fffef7", "#006c66", "#101a20"
    im = Image.new("RGB", (w, h), paper)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, w, round(4 * px)), fill=teal)
    draw.rectangle((0, round(17 * px), w, h), fill=teal)
    for text, y, pt, color in [
        ("SAMPLE ONLY", 2, 5.4, paper),
        ("DO NOT USE", 12.4, 4.4, ink),
        ("LOT   0000", 15, 4.0, ink),
    ]:
        font = ImageFont.truetype("fonts/Hippocratic-Bold.ttf", round(pt * dpi / 72))
        draw.text((w // 2, round(y * px)), text, font=font, anchor="mm", fill=color)
    if face is None:
        return im
    data, upem, run, advance = face
    scale = 8
    size = round(6 * dpi / 72 * scale)
    font = ImageFont.truetype(BytesIO(data), size, layout_engine=ImageFont.Layout.BASIC)
    mask = Image.new("L", (w * scale, h * scale))
    for glyph, x, y in run:
        anchor = (
            round((w * scale - advance * size / upem) / 2 + x * size / upem),
            round(8.5 * px * scale - y * size / upem),
        )
        ImageDraw.Draw(mask).text(anchor, glyph, font=font, anchor="ls", fill=255)
    mask = mask.resize(im.size, Image.Resampling.BOX).point(
        lambda p: 255 if p >= 128 else 0
    )
    im.paste(ink, mask=mask)
    return im


if os.getenv("BLANK"):
    texture(300).save(OUT / "blank.png")
    raise SystemExit

faces = [shape(ARIAL, False), shape(SCAN, False), shape(SCAN, True)]
assert faces[1][3] == faces[2][3]
for dpi in [203, 300]:
    for i, face in enumerate(faces):
        texture(dpi, face).save(OUT / f"{dpi}-{i}.png")
