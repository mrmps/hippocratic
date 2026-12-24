"""Illustrative frames for the three clinical pairs. Only the isolated fields are scored."""

from functools import lru_cache

from pair_data import OUT
from PIL import Image, ImageDraw, ImageFont

INK = "#173342"
MUTED = "#526674"
WHITE = "#ffffff"
FRAME = (208, 105, 312, 145)


@lru_cache(None)
def face(name, weight, size):
    path = (
        "/System/Library/Fonts/Supplemental/"
        + name
        + (" Bold" if weight == 700 else "")
        + ".ttf"
    )
    return ImageFont.truetype(path, round(size * 2))


def twice(values):
    return tuple(v * 2 for v in values)


@lru_cache(None)
def setting(kind):
    im = Image.new("RGB", (1040, 500))
    draw = ImageDraw.Draw(im)

    def box(coords, color, r=0, border=None):
        draw.rounded_rectangle(
            twice(coords), r * 2, fill=color, outline=border, width=2
        )

    def label(x, y, s, size=12, bold=False, color=INK, anchor="ls"):
        draw.text(
            twice((x, y)),
            s,
            fill=color,
            font=face("Arial", 700 if bold else 400, size),
            anchor=anchor,
        )

    if kind == "lens":
        box((0, 0, 520, 250), "#cdd9df")
        box((29, 21, 501, 239), "#b1c0c9", 7)
        box((21, 14, 493, 232), "#fdfdfb", 6, "#a4b8c0")
        box((21, 14, 107, 232), "#195268", 6)
        box((101, 14, 108, 232), "#195268")
        for shape in [(42, 95, 88, 141), (38, 64, 95, 172)]:
            draw.ellipse(twice(shape), outline="#a2c9d1", width=3)
        label(65, 204, "IOL", 15, True, WHITE, "ms")
        label(133, 47, "Posterior chamber lens", 19, True)
        label(133, 69, "Foldable intraocular lens", 13, False, MUTED)
        box((132, 85, 470, 86), "#cedadc")
        label(133, 130, "POWER", 13, True)
        label(324, 131, "D", 15, True)
        label(470, 130, "MA60MA", 15, True, anchor="rs")
        box((132, 165, 470, 166), "#cedadc")
        label(133, 201, "STERILE", 11, True)
        label(203, 201, "Single use", 11)
        for x in range(355, 466, 5):
            box((x, 182, x + 1 + (x * 7) % 3, 211), INK)
    elif kind == "printout":
        box((0, 0, 520, 250), "#b5b8b7")
        box((41, -4, 486, 255), "#9eabaa")
        box((34, -4, 479, 255), "#f9f8f1")
        label(57, 33, "IOLMaster", 19, True)
        label(455, 33, "Lens calculation", 13, True, anchor="rs")
        box((57, 49, 456, 50), "#6c777b")
        label(57, 76, "Postoperative refraction", 13, True)
        label(57, 129, "Target refraction", 14)
        label(324, 130, "D", 14)
        box((57, 168, 456, 169), "#929a99")
        label(57, 193, "Formula", 12, True)
        label(191, 193, "Lens power", 12, True)
        label(455, 193, "Predicted refraction", 12, True, anchor="rs")
        box((57, 203, 456, 204), "#adb4b3")
        label(57, 226, "Optical biometry", 11, False, MUTED)
    elif kind == "troponin":
        box((0, 0, 520, 250), "#e5edf2")
        box((0, 0, 520, 41), "#17496b")
        label(20, 27, "Lab results", 16, True, WHITE)
        label(499, 26, "Chemistry", 12, False, WHITE, "rs")
        box((12, 56, 508, 233), WHITE, 5, "#c4d0d9")
        box((13, 57, 507, 91), "#f4f7fa")
        for x, title in [
            (25, "Test"),
            (221, "Result"),
            (325, "Units"),
            (438, "Status"),
        ]:
            label(x, 78, title, 12, True, MUTED)
        box((13, 91, 507, 92), "#cad6df")
        label(25, 130, "Troponin I", 15, True)
        label(325, 130, "PG/ML", 13)
        label(438, 130, "Final", 13, True, "#166854")
        box((13, 160, 507, 161), "#dce4e9")
        label(25, 186, "Specimen", 12, True, MUTED)
        label(25, 209, "Plasma", 13)
        label(221, 186, "Department", 12, True, MUTED)
        label(221, 209, "Core laboratory", 13)

    draw.rounded_rectangle(twice(FRAME), 9, outline="#ce4c08", width=4)
    return im


if __name__ == "__main__":
    for i, kind in enumerate(["lens", "printout", "troponin"]):
        setting(kind).save(OUT / f"frame-{i}.png")
