"""Stage only reviewed data, fonts and licenses, then verify desktop and mobile."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import copyfile
from threading import Thread

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--url')
args = parser.parse_args()
site = Path('dist/atlas')
if not args.url:
    for f in ['maude/index.html','maude/results.json','maude/probes.json','fonts/OFL.txt','fonts/hippocratic.css',
              'upstream/LICENSE', *[f'fonts/Hippocratic-{s}.{ext}' for s in ['Regular','Bold']
                                    for ext in ['ttf','woff2']],
              'upstream/LiberationSans-Regular.ttf','upstream/LiberationSans-Bold.ttf']:
        dest = site/f
        dest.parent.mkdir(parents=True, exist_ok=True)
        copyfile(f, dest)
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    for name, file in [('control','upstream/LiberationSans-Regular.ttf'),('candidate','fonts/Hippocratic-Regular.ttf')]:
        image = Image.new('L', (32,30))
        font = ImageFont.truetype(file, 14)
        ImageDraw.Draw(image).text((14,28), '.1', font=font, fill=255, anchor='ls')
        image = image.filter(ImageFilter.GaussianBlur(.55)).point(lambda v:255 if v>=144 else 0)
        image = image.crop((12,16,30,30))
        ink = Image.new('RGBA',image.size,'#15392e')
        ink.putalpha(image)
        ink.save(site/'maude'/f'{name}.png')
    (site/'index.html').write_text('<!doctype html><meta charset=utf-8><title>Hippocratic</title>'
                                   '<meta http-equiv=refresh content="0;url=maude/index.html">'
                                   '<a href="maude/index.html">Open clinical specimens</a>')
    server = ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=str(site)))
    Thread(target=server.serve_forever,daemon=True).start()
    args.url = f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width in [1280,390]:
        page = browser.new_page(viewport={'width':width,'height':950})
        errors = []
        page.on('pageerror', lambda err:errors.append(str(err)))
        page.goto(args.url,wait_until='domcontentloaded')
        page.locator('.panel').first.wait_for(timeout=12000)
        page.evaluate('document.fonts.ready')
        page.evaluate('Promise.all(Array.from(document.images, img => img.decode()))')
        assert page.evaluate("document.fonts.check('38px Hippocratic') && document.fonts.check('38px Base')")
        assert page.locator('.plot span').count()==126
        assert page.evaluate("async () => (await (await fetch('probes.json')).json()).length") == 153
        expected = json.loads(Path('maude/results.json').read_text())
        assert page.locator('#list button').count() == len(expected['cases'])
        assert page.evaluate("async () => (await (await fetch('results.json')).json()).styles") == expected['styles']
        assert page.evaluate("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
        page.screenshot(path=f'dist/atlas-{width}.png')
        page.select_option('#filter','maude')
        assert page.locator('#list button').count() >= 7
        page.click('#next')
        page.check('#bold')
        page.check('#blur')
        page.fill('#query','1544104')
        assert page.locator('.sample').first.inner_text().split()==['.1','1']
        page.select_option('#filter','')
        page.fill('#query','propranolol')
        page.locator('#list button').last.click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        page.close()
    browser.close()
