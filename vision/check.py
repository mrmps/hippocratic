"""Check the published report or a local HTTP preview and retain screenshots."""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in (1360,390):
        page = browser.new_page(viewport={'width':width,'height':980})
        errors = []
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(sys.argv[1].rstrip('/')+'/vision.html')
        page.wait_for_selector('.example')
        page.evaluate('document.fonts.ready')
        page.evaluate("""async () => {
          const sheet=new Image();sheet.src='crops.png';await sheet.decode()
        }""")
        assert page.locator('.rate').count()==18
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        for value in ['7','9']:
            page.select_option('#model',value)
            page.screenshot(path=f'dist/vision-{width}-{value}.png')
            assert 'Hippocratic' in page.inner_text('#findings')
        page.select_option('#size','12')
        page.select_option('#blur','0.65')
        page.select_option('#kind','ID')
        page.select_option('#filter','all')
        assert page.locator('.example').count()==48
        page.locator('.example').first.scroll_into_view_if_needed()
        page.screenshot(path=f'dist/crops-{width}.png')
        page.check('[name=ease][value=Tie]')
        page.check('[name=appearance][value=A]')
        page.click('#taste button')
        assert 'Saved locally' in page.inner_text('#reveal')
        assert json.loads(page.evaluate("localStorage.getItem('id-ratings')"))[0]['answers']['ease']=='Tie'
        assert not errors, errors
        page.close()
    browser.close()
