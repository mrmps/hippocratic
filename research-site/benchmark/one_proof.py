"""Draw the proposed numeral in context without changing the measured font."""

import base64
import io
from pathlib import Path

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright


def face(weight, proposal):
    font = TTFont(f"public/decimal/{weight}.ttf")
    if proposal:
        points = font["glyf"]["one"].coordinates
        right, left = (points[i][0] - 65 for i in (0, 6))
        for i in (0, 1, 6, 7, 8, 11):
            x, y = points[i]
            points[i] = x - 65, y
        for i in (2, 3):
            points[i] = right + 147, points[i][1]
        for i in (4, 5):
            points[i] = left - 147, points[i][1]
        original = TTFont(f"public/Inter-{weight}.woff2")
        for i in (9, 10):
            points[i] = points[i][0], original["glyf"]["one"].coordinates[i - 4][1]
    buf = io.BytesIO()
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


css = "".join(
    f"@font-face{{font-family:{name};font-weight:{w};src:url(data:font/ttf;base64,{face(w, name == 'Proposed')})}}"
    for w in [400, 700]
    for name in ["Measured", "Proposed"]
)
html = (
    """<style>body{font:18px Arial;color:#15312c;margin:0;padding:32px 42px}main{display:flex;gap:24px}section{flex:1;background:#f2f6f4;border-radius:16px;padding:24px 30px}h2{font:600 20px Arial;margin:0}header{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:22px}small{color:#49675f;font:16px Arial}.digit{text-align:center;font-size:220px;line-height:1.25}p{font-size:42px;margin:0 0 12px}b{font-size:32px}"""
    + css
    + """</style><header><h2>Hippocratic · Numeral 1</h2><small>Same size and character width</small></header><main>"""
)
for name, title in [
    ("Measured", "Decimal · tested"),
    ("Proposed", "Balanced foot · untested"),
]:
    html += f'<section style="font-family:{name}"><h2>{title}</h2><div class="digit">1</div><p>1.27 mg</p><b>11.8 mL/h  ·  I1l</b></section>'
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        viewport={"width": 970, "height": 600}, device_scale_factor=1.5
    )
    page.set_content(html + "</main>")
    page.evaluate("document.fonts.ready")
    assert page.evaluate("Array.from(document.fonts).every(f=>f.status==='loaded')")
    page.locator("body").screenshot(path="docs/one-proof.png")
    browser.close()
