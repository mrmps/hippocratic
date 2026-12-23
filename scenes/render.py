"""Run from the project root. Build the reading room and capture every scene in Chromium."""
import asyncio
import json
import shutil
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from identifier import build_identifier
from PIL import Image
from playwright.async_api import async_playwright

site = Path('dist/room')
images = Path('dist/clinical-scenes')
for folder in [site, images]:
    folder.mkdir(parents=True, exist_ok=True)
for name in ['bench.js','index.html','id.html','specimen.html','id-table.js','id-pairs.ts','read.html','trial.html','trial.js','cases.ts','compare.css','compare.js','workstation.js','room.css','room.js','devices.js','records.js','pack.js','pack.css','products.js']:
    shutil.copyfile(Path('scenes') / name, site / name)
for style in ['Regular','Bold']:
    font = TTFont(f'upstream/LiberationSans-{style}.ttf')
    font.flavor = 'woff2'
    font.save(site / (style.lower()+'.woff2'))
subprocess.run(['bun','scenes/build.ts'],check=True)
subprocess.run([sys.executable,'vision/stage.py'],check=True)
if Path('vision/table/bench.json.gz').exists():
    subprocess.run([sys.executable,'vision/pack_table.py','--stage'],check=True)
licenses = [Path('upstream/LICENSE').read_text()]
faces = build_identifier(site)
subprocess.run([sys.executable,'vision/package_id.py'],check=True)
subprocess.run([sys.executable,'vision/score_id.py'],check=True)
for style, weight in [('Regular',400),('Bold',700)]:
    faces.append(f'@font-face{{font-family:Candidate;font-weight:{weight};src:url(HippocraticID-{style}.woff2)}}')
for family, slug in [('Base',None),('Hippocratic',None),('Inter','inter'),('Atkinson','atkinson-hyperlegible-next')]:
    if slug:
        directory = Path('compare/node_modules/@fontsource') / slug
        licenses.append((directory/'LICENSE').read_text())
    for style, weight in [('Regular',400),('Bold',700)]:
        for subset in (['latin','greek'] if family=='Inter' else ['latin']):
            if slug:
                src = directory/'files'/f'{slug}-{subset}-{weight}-normal.woff2'
            elif family=='Hippocratic':
                src = Path('fonts')/f'Hippocratic-{style}.woff2'
            else:
                src = site/(style.lower()+'.woff2')
            if src.parent!=site:
                shutil.copyfile(src,site/src.name)
            ranges = 'unicode-range:U+0370-03FF;' if subset=='greek' else ''
            faces.append(f'@font-face{{font-family:{family};font-weight:{weight};src:url({src.name});{ranges}}}')
(site/'faces.css').write_text('\n'.join(faces))
(site/'LICENSE.txt').write_text('\n\n'.join(licenses))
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
    await page.goto(url+'read.html')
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
            await page.goto(url+'read.html')
            await page.wait_for_selector('[data-focus]')
            await page.evaluate('document.fonts.ready')
            await page.screenshot(path=f'dist/room-{width}.png',full_page=True)
            await page.click('#browse')
            assert await page.locator('#grid button').count()==len(cases)
            await page.fill('#find','4.5 mg')
            await page.locator('#grid button').first.click()
            await page.wait_for_url('**/read.html#clinical-1')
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
        for width in [1360,390]:
            page = await browser.new_page(viewport={'width':width,'height':1000})
            await page.goto(url+'?capture=1')
            await page.wait_for_selector('#rows [data-focus]')
            data = json.loads((site/'writing.json').read_text())
            assert await page.locator('#rows tr').count()==sum(len(c['appearsIn']) for c in data['cases'])
            await page.select_option('#scope','focus')
            assert await page.locator('#rows tr').count()==sum(len(c.get('focus',{}).get('where',[])) for c in data['cases'])
            await page.screenshot(path=f'dist/focus-{width}.png')
            await page.select_option('#scope','all')
            assert await page.locator('#rows tr').count()==sum(len(c['appearsIn']) for c in data['cases'])
            await page.screenshot(path=f'dist/table-{width}.png')
            await page.select_option('#place','pacs')
            await page.wait_for_selector('#rows [data-focus]')
            assert 'ID O1I8' in await page.inner_text('#rows')
            await page.select_option('#left','Inter')
            await page.select_option('#right','Atkinson')
            await page.select_option('#place','')
            await page.select_option('#order','case')
            await page.locator('#rows tr').last.scroll_into_view_if_needed()
            await page.locator('#rows tr').last.locator('[data-focus]').first.wait_for()
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            await page.close()
        await browser.close()

asyncio.run(build())
server.shutdown()
with ZipFile('dist/clinical-scenes.zip','w') as archive:
    for path in files+[images/'cases.json',site/'sheet.jpg']:
        archive.write(path,path.name)
