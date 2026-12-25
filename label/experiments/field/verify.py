from pathlib import Path
from playwright.sync_api import sync_playwright
import json
here=Path(__file__).resolve().parent
with sync_playwright() as pw:
    chrome=next(Path.home().glob("Library/Caches/ms-playwright/chromium-1255/*/*.app/Contents/MacOS/Google Chrome for Testing"),None)
    b=pw.chromium.launch(executable_path=str(chrome) if chrome else None)
    p=b.new_page(viewport=dict(width=980,height=600))
    p.goto((here/'probe.html').as_uri())
    with p.expect_download() as dl:
        p.click('button',timeout=5000)
    report=json.loads(dl.value.path().read_text())
    assert any(r['available'] for r in report['results'])
    dl.value.save_as(here/'report.json')
    p.screenshot(path=here/'probe.png')
    print([(r['family'],r.get('pt'),len(r.get('changes',[]))) for r in report['results']])
