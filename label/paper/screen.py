"""From the repository root, after compare/build.py and the label font build."""

import base64
import csv
import hashlib
import io
from itertools import product

import numpy as np
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright
from press import FACES, OUT
from press import REPORTS as SAMPLES

CELLS = list(product(SAMPLES, range(10, 15)))

DRAW = """async ([fonts, cells]) => {
    const c = document.createElement("canvas");
    c.width = 256;
    c.height = cells.length * 24;
    const ctx = c.getContext("2d");
    const widths = [];
    for (const [i, data] of fonts.entries()) {
        const bytes = Uint8Array.from(atob(data), ch => ch.charCodeAt(0));
        const font = await new FontFace("Face"+i, bytes).load();
        document.fonts.add(font);
        cells.forEach(([text, size], j) => {
            ctx.font = size+"px Face"+i;
            const width = ctx.measureText(text).width;
            if (width > 118 || (i && widths[j] !== width)) throw Error(text);
            widths[j] = width;
            ctx.fillText(text, 4 + 128*i, 17 + 24*j);
        });
    }
    return [widths, c.toDataURL().split(",")[1]];
}"""


def capture(browser, path):
    # Keep the period glyph ID, pair positioning and advance in the control.
    font = TTFont(path, recalcTimestamp=False)
    cmap = font.getBestCmap()
    assert all(ord(ch) in cmap for ch in "".join(SAMPLES))
    font["glyf"][cmap[ord(".")]] = TTGlyphPen(None).glyph()
    blank = io.BytesIO()
    font.save(blank)
    pair = [
        base64.b64encode(data).decode()
        for data in (path.read_bytes(), blank.getvalue())
    ]
    page = browser.new_page(device_scale_factor=1)
    widths, url = page.evaluate(DRAW, [pair, CELLS])
    page.close()
    raster = Image.open(io.BytesIO(base64.b64decode(url))).getchannel("A")
    return widths, raster


def evaluate(browser, writer):
    images = {}
    for name, path in FACES.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        widths, raster = capture(browser, path)
        for blur in (0, 0.5, 0.9):
            alpha = raster.filter(ImageFilter.GaussianBlur(blur))
            for cutoff in (90, 135, 180):
                cells = (np.asarray(alpha) >= cutoff).reshape(len(CELLS), 24, 256)
                for (text, size), cell, width in zip(CELLS, cells, widths):
                    full, control = np.split(cell, 2, axis=1)
                    assert not (control & ~full).any()
                    delta = full & ~control
                    near = Image.fromarray(control.astype("uint8")).filter(
                        ImageFilter.MaxFilter(3)
                    )
                    touches = (delta & np.asarray(near)).any()
                    result = (
                        "gone" if not delta.any() else "touch" if touches else "clear"
                    )
                    writer.writerow(
                        [
                            name,
                            text,
                            size,
                            blur,
                            cutoff,
                            delta.sum(),
                            result,
                            width,
                            browser.version,
                            digest,
                        ]
                    )
                    images[name, text, size, blur, cutoff] = full
    return images


def figure(images):
    text, size, blur, cutoff = "1.7 MMOL/L", 14, 0.9, 90
    sheet = Image.new("RGB", (1400, 360), "#f1f5f4")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype("fonts/Hippocratic-Bold.ttf", 32)
    note = ImageFont.truetype("fonts/Hippocratic-Regular.ttf", 25)
    ref = "Arial" if "Arial" in FACES else "Liberation Sans"
    for x, name in [(20, ref), (710, "Hippocratic Label")]:
        draw.rectangle((x, 20, x + 669, 275), "white")
        draw.text((x + 32, 36), name, "#143a35", title)
        mask = images[name, text, size, blur, cutoff]
        assert not mask[:, 92:].any()
        glyphs = Image.fromarray(~mask[:, 2:92]).resize(
            (630, 168), Image.Resampling.NEAREST
        )
        sheet.paste(glyphs, (x + 20, 90))
    draw.text(
        (52, 302),
        f"Chromium   /   {size} px   /   {blur} px blur   /   threshold {cutoff} of 255   /   7× enlargement",
        "#304c45",
        note,
    )
    sheet.save(OUT / "screen.png")


if __name__ == "__main__":
    with sync_playwright() as pw, (OUT / "screen.csv").open("w", newline="") as fp:
        browser = pw.chromium.launch()
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(
            [
                "font",
                "text",
                "px",
                "blur",
                "threshold",
                "pixels",
                "result",
                "width",
                "chromium",
                "sha256",
            ]
        )
        images = evaluate(browser, writer)
        browser.close()
    figure(images)
