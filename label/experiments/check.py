from pathlib import Path
from playwright.sync_api import sync_playwright
import json
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=str(next(Path.home().glob('Library/Caches/ms-playwright/chromium-1255/*/*.app/Contents/MacOS/Google Chrome for Testing'))))
    p=b.new_page()
    p.goto(Path('index.html').resolve().as_uri())
    p.click('#start')
    for _ in range(48):
        p.fill('input','1')
        p.press('input','Enter')
    with p.expect_download() as dl: p.click('a')
    result=json.loads(dl.value.path().read_text())
    print(len(result['rows']),sum(r['correct'] for r in result['rows']),p.locator('#end').inner_text())
