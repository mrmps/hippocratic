"""Run against the local Next development server from the repository root."""
import hashlib
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

url = 'http://127.0.0.1:3417/'
out = Path('dist/table-check')
out.mkdir(parents=True, exist_ok=True)
report = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in [1360, 390]:
        page = browser.new_page(viewport={'width': width, 'height': 960})
        page.goto(url)
        assert page.locator('tbody tr').count() == 128
        assert page.locator('.scene i').count() == 768
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=out/f'next-{width}.png')
        page.get_by_label('Signals vs').select_option('Inter')
        page.get_by_role('button', name='Regressions 58').click()
        assert page.locator('tbody tr').count() == 55
        page.get_by_label('Test set').select_option('original')
        assert page.locator('tbody tr').count() == 4
        page.close()
    for path, count in [('clinical.html', 1457), ('id.html', 874)]:
        page = browser.new_page()
        page.goto(url+path)
        page.wait_for_selector('.target-box')
        report[path] = page.locator('tbody tr').count()
        assert report[path] == count
        page.screenshot(path=out/f'next-{path}.png')
        page.close()
    page = browser.new_page(java_script_enabled=False)
    page.goto(url)
    report['server_rendered_rows'] = page.locator('tbody tr').count()
    assert report['server_rendered_rows'] == 128
    browser.close()

images = json.loads(Path('web/public/indicators.json').read_text())['images']
for key, *_ in images:
    image = Image.open(Path('web/public/scenes')/(key+'.webp')).convert('RGB')
    assert hashlib.sha256(image.tobytes()).hexdigest() == key
report['verified_images'] = len(images)
(out/'next.json').write_text(json.dumps(report, indent=2))
print(report)
