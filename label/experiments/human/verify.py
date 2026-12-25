from pathlib import Path
from playwright.sync_api import sync_playwright
import json
home = Path(__file__).resolve().parent
with sync_playwright() as pw:
    builds=Path.home().glob('Library/Caches/ms-playwright/chromium-*/*/*.app/Contents/MacOS/Google Chrome for Testing')
    chrome=max(builds, default=None)
    browser=pw.chromium.launch(executable_path=str(chrome) if chrome else None)
    page=browser.new_page(viewport={'width':960,'height':800})
    page.goto((home/'Trial.html').as_uri())
    page.wait_for_selector('#go:enabled', timeout=4000)
    page.screenshot(path=home/'preview.png')
    page.click('#go')
    for i in range(68):
        page.wait_for_selector('input:enabled')
        if i==5:
            page.evaluate('window.dispatchEvent(new Event("blur"))')
        if i==4:
            page.evaluate('''window.fast=0; frames=async n=>{fast+=n*frame;return fast}''')
        page.fill('input',page.evaluate("trials[rows.length].v") if i%5 else '8')
        page.press('input','Enter')
    with page.expect_download() as dl:
        page.click('a')
    data = json.loads(dl.value.path().read_text())
    data['synthetic']=True
    rows=data['rows']
    assert len(rows)==68 and sum(r['correct'] for r in rows)==54
    assert not rows[5]['valid'] and rows[5]['interrupted']
    for arm in [0,1]:
        adaptive=[r['ms'] for r in rows if r['mode']=='adaptive' and r['arm']==arm]
        assert len(adaptive)==16 and min(adaptive)!=max(adaptive)
    (home/'synthetic.json').write_text(json.dumps(data,indent=2))
    print('Passed: 68 responses, adaptive paths, interruption, download. Synthetic timing after practice.')
