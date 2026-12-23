"""Browser acceptance of the actual kit and interactive specimen. Pass the site root."""
import sys
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

root = sys.argv[1].rstrip('/')
with sync_playwright() as pw:
    for engine in [pw.chromium,pw.webkit,pw.firefox]:
        browser=engine.launch()
        for width in [1360,390]:
            page=browser.new_page(viewport={'width':width,'height':960})
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(root+'/id.html')
            page.wait_for_selector('tbody tr')
            assert page.locator('tbody tr').count()==874
            assert page.locator('tbody td').count()==3496
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.evaluate('document.fonts.ready')
            page.screenshot(path=f'dist/id-table-{engine.name}-{width}.png')
            page.select_option('#origin','Model error')
            assert page.locator('tbody tr').count()==320
            page.select_option('#place','pacs')
            page.fill('#search','O1I8')
            assert page.locator('tbody tr').count()>0
            page.click('#bold')
            page.select_option('thead select >> nth=0','Inter')
            page.goto(root+'/specimen.html')
            page.wait_for_selector('.widths span')
            page.evaluate('document.fonts.ready')
            assert page.evaluate("""document.fonts.check('24px Candidate') &&
                document.fonts.check('bold 24px Candidate') &&
                document.documentElement.scrollWidth<=innerWidth""")
            page.screenshot(path=f'dist/id-{engine.name}-{width}.png',full_page=True)
            page.click('#bold')
            page.fill('#a','W'*16)
            assert 'clipped' in page.locator('.widths').first.inner_text()
            page.click('#reset')
            assert 'clipped' not in page.locator('.widths').first.inner_text()
            page.locator('[name=ease]').first.check()
            page.locator('[name=looks]').last.check()
            page.click('#ballot button')
            assert 'Hippocratic ID' in page.inner_text('#verdict')
            if engine.name=='chromium' and width==1360:
                with page.expect_download() as downloaded:
                    page.click('.download')
                with ZipFile(downloaded.value.path()) as kit:
                    for path in Path('fonts/id').iterdir():
                        if not path.name.startswith('.'):
                            assert kit.read(path.name)==path.read_bytes()
            page.goto(root+'/id-results.html')
            assert page.locator('.matrix').count()==3
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert not errors,errors
            page.close()
        browser.close()
