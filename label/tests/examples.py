"""Exercise the offline demo, then export a print specimen and a Word sample."""

from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.shared import Pt
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

root = Path("examples")
Path("artifacts").mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in (390, 1280):
        page = browser.new_page(viewport={"width": width, "height": 940})
        page.goto((root / "index.html").resolve().as_uri())
        page.wait_for_selector("#print:enabled", timeout=5000)
        for size in (12, 14, 18, 20, 16):
            page.select_option("#size", label=f"{size} px")
            assert page.evaluate("""()=>{
              const [a,b]=document.querySelectorAll('section')
              return a.textContent===b.textContent && a.offsetHeight===b.offsetHeight &&
                 document.body.scrollWidth<=innerWidth &&
                 [...document.querySelectorAll('td,th,.label')].every(e=>e.scrollWidth<=e.clientWidth+1)
            }""")
        page.locator("summary").click()
        page.locator("#cutoff").press("End")
        assert page.locator("output").text_content() == "240"
        page.reload()
        page.wait_for_selector("#print:enabled")
        page.screenshot(path=f"artifacts/demo-{width}.png", full_page=True)
    page.pdf(
        path=root / "comparison.pdf",
        format="A4",
        margin={k: "15mm" for k in ("top", "bottom", "left", "right")},
    )
    browser.close()
pdf = PdfReader(root / "comparison.pdf")
assert len(pdf.pages) == 1
text = pdf.pages[0].extract_text()
assert text.count("metFORMIN") == 2 and text.count("0.5 mg/dL") == 2
names = [
    str(f.get_object().get("/BaseFont"))
    for f in pdf.pages[0]["/Resources"]["/Font"].values()
]
assert any("Hippocratic" in n for n in names) and any(
    "LiberationSans" in n for n in names
), names
print(names)

doc = Document()
doc.core_properties.author = "Hippocratic contributors"
doc.styles["Normal"].font.name = "Hippocratic"
doc.styles["Normal"].font.size = Pt(12)
doc.add_paragraph().add_run("Handoff · typography specimen").bold = True
doc.add_paragraph(
    "Synthetic example for evaluation only. Install both Hippocratic fonts before opening."
)
for title, body in [
    ("Medication list", "Insulin glargine · metFORMIN · Lisinopril"),
    ("Laboratory results", "Bilirubin, total    0.5 mg/dL\nAlbumin    4.1 g/dL"),
    ("Specimen label", "TEST ONLY · IL101\nPlasma · 1.5 mL"),
]:
    doc.add_paragraph().add_run(title).bold = True
    doc.add_paragraph(body)
doc.save(root / "handoff.docx")
with ZipFile(root / "handoff.docx") as archive:
    assert b"Hippocratic" in archive.read("word/styles.xml")
    assert b"metFORMIN" in archive.read("word/document.xml")
