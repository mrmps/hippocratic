"""Verify the downloadable candidate in clean browser contexts, with no network."""
import hashlib
import json
import tempfile
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

out = Path("dist/release-check")
out.mkdir(parents=True, exist_ok=True)
bundle = Path("fonts/nova/HippocraticNova-0.400-rc1.zip")
report = {"sha256": hashlib.sha256(bundle.read_bytes()).hexdigest(), "engines": {}}
with tempfile.TemporaryDirectory() as folder, ZipFile(bundle) as archive, sync_playwright() as pw:
    archive.extractall(folder)
    root = Path(folder)
    entries = (root / "SHA256SUMS").read_text().splitlines()
    assert len(entries) == len(archive.namelist()) - 1
    for entry in entries:
        digest, name = entry.split("  ", 1)
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
    for engine in (pw.chromium, pw.firefox, pw.webkit):
        browser = engine.launch()
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((root / "index.html").as_uri())
        for href in page.locator("a[href]").evaluate_all("els=>els.map(a=>a.getAttribute('href'))"):
            assert (root / href).is_file(), href
        for weight in [400, 700]:
            assert page.evaluate("""async weight => {
                const faces=await document.fonts.load(weight+' 18px "Hippocratic Nova"', 'I1l μg')
                return faces.length===2 && faces.every(f=>f.status==='loaded')
            }""", weight), engine.name
        for width in [375, 1280]:
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.screenshot(path=out / f"{engine.name}-{width}.png", full_page=True)
        if engine.name == "chromium":
            pdf = out / "print.pdf"
            page.pdf(path=pdf, format="A4", print_background=True)
            text = " ".join(p.extract_text() for p in PdfReader(pdf).pages)
            for phrase in ["0.15 mg", "100 UNITS/ML", "269/284", "270/284"]:
                assert phrase in text, (phrase, text[:400])
        page.get_by_role("link", name="Review the 142 scenes").click()
        page.wait_for_url("**/evidence/index.html")
        assert page.locator("img").count() >= 284
        assert not errors, errors
        report["engines"][engine.name] = browser.version
        browser.close()
(out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
