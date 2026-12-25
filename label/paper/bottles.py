"""Use the existing case viewer with two real font files and underlining disabled."""

from pathlib import Path

from playwright.sync_api import sync_playwright
from press import FACES, OUT

root = Path("dist/explorer")
before = "Arial" if "Arial" in FACES else "Liberation Sans"
names = [before, "Hippocratic Label"]


def route(req):
    path = req.request.url.split("?", 1)[0].removeprefix("https://local.test/")
    if path == "vial.js":
        src = (
            (root / path)
            .read_text()
            .replace('"lab/Hippocratic-Regular.woff2"', 'i + ".ttf"')
            .replace(
                "featureSettings: '\"ss01\" ' + i", "featureSettings: '\"ss01\" 0'"
            )
        )
        req.fulfill(body=src, content_type="text/javascript")
    elif path in ("0.ttf", "1.ttf"):
        req.fulfill(path=FACES[names[int(path[0])]], content_type="font/ttf")
    else:
        req.fulfill(path=root / path)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        viewport={"width": 1140, "height": 980}, device_scale_factor=2
    )
    page.route("https://local.test/**", route)
    for case, dpi in [(648844, 203), (976225, 300)]:
        page.goto(f"https://local.test/cases.html?case=maude-{case}&dpi={dpi}&size=12")
        page.wait_for_selector("#preview[data-ready=yes]")
        assert "6 pt" in page.locator("#limits").inner_text()
        for i, name in enumerate(names):
            panel = page.locator(".panel").nth(i)
            panel.locator("h2").evaluate(
                "(e,t)=>e.textContent=t", f"{name} · {dpi} dpi / 12 px"
            )
            panel.locator(".order").evaluate(
                "(e,i)=>{e.style.fontFamily='Vial'+i;e.style.fontFeatureSettings='normal'}",
                i,
            )
        page.evaluate("document.fonts.ready")
        assert page.locator("canvas").evaluate_all(
            "els=>els[0].toDataURL()!==els[1].toDataURL()"
        )
        page.locator("#preview").screenshot(path=OUT / f"bottles-{dpi}.png")
    browser.close()
