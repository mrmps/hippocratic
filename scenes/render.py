"""Run from the project root. Build the reading room and capture every scene in Chromium."""
import asyncio
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from PIL import Image
from playwright.async_api import async_playwright

site = Path('dist/room')
images = Path('dist/clinical-scenes')
for folder in [site, images]:
    folder.mkdir(parents=True, exist_ok=True)
for name in ['index.html','room.css','room.js','devices.js','records.js','pack.js','pack.css','products.js']:
    shutil.copyfile(Path('scenes') / name, site / name)
for style in ['Regular','Bold']:
    font = TTFont(f'upstream/LiberationSans-{style}.ttf')
    font.flavor = 'woff2'
    font.save(site / (style.lower()+'.woff2'))
shutil.copyfile('upstream/LICENSE',site / 'LICENSE.txt')
settings = json.loads(Path('scenes/settings.json').read_text())
source = {row['id']:row for row in json.loads(Path('maude/results.json').read_text())['cases']}
assert source.keys() == settings.keys() and len(settings) == 117
cases = [dict({k:v for k,v in source[key].items() if k!='scores'},type=value)
         for key,value in settings.items()]
for folder in [site, images]:
    (folder/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
server = ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(site)))
Thread(target=server.serve_forever,daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'
sheet = Image.new('RGB',(9*200,13*132))
files = [images/f"{i+1:03}-{c['id']}.png" for i,c in enumerate(cases)]

async def capture(browser, start):
    page = await browser.new_page(viewport={'width':1000,'height':702})
    await page.goto(url)
    await page.wait_for_selector('[data-focus]')
    await page.add_style_tag(content="""
    #frame{position:fixed;inset:0 auto auto 0;width:1000px;height:660px;border-radius:0;z-index:5}
    .tools{position:fixed;inset:660px 0 0;background:#173e38;color:white;z-index:6;
      margin:0;padding:0 16px;font-size:15px;justify-content:space-between}
    .tools button{display:none}.tools span{color:white;font-size:15px}
    """)
    for i in range(start,len(cases),5):
        c = cases[i]
        await page.evaluate("""async n=>{
          show(n)
          await document.fonts.ready
          fit()
          document.querySelector('.tools span').textContent=
            'Hippocratic   /   '+(n+1)+'   ·   '+cases[n].id+'     —     Reconstructed example only. Never use for care.'
        }""",i)
        target = page.locator('[data-focus]')
        assert await target.count()==1 and await target.is_visible(), c['id']
        await page.screenshot(path=files[i])
        with Image.open(files[i]) as im:
            sheet.paste(im.crop((0,0,1000,660)).resize((200,132),Image.Resampling.LANCZOS),
                        (i%9*200,i//9*132))
    await page.close()

async def build():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        await asyncio.gather(*(capture(browser,n) for n in range(5)))
        sheet.save(site/'sheet.jpg',quality=88)
        for width in [390,1360]:
            page = await browser.new_page(viewport={'width':width,'height':940})
            await page.goto(url)
            await page.wait_for_selector('[data-focus]')
            await page.evaluate('document.fonts.ready')
            await page.screenshot(path=f'dist/room-{width}.png',full_page=True)
            await page.click('#browse')
            assert await page.locator('#grid button').count()==len(cases)
            await page.fill('#find','4.5 mg')
            await page.locator('#grid button').first.click()
            await page.wait_for_url('**/#clinical-1')
            await page.click('#zoom')
            await page.click('#soft')
            await page.click('#reveal')
            assert '45 mg' in await page.inner_text('#answer')
            await page.fill('#note','Test contrast')
            await page.click('#next')
            await page.click('#prev')
            await page.wait_for_function("document.getElementById('note').value==='Test contrast'")
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            await page.close()
        await browser.close()

asyncio.run(build())
server.shutdown()
with ZipFile('dist/clinical-scenes.zip','w') as archive:
    for path in files+[images/'cases.json',site/'sheet.jpg']:
        archive.write(path,path.name)
