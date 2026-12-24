"""Capture matched clinical settings in Chromium. Run after scenes/render.py."""
import asyncio
import hashlib
import io
import json
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

SITE = Path('dist/room')
DEST = Path('dist/benchmark/clinical')
FONTS = ['Base','Hippocratic','Inter','Atkinson']
W, H, N = 320, 160, 4


def target(c, p):
    i = c['illustration']
    a, b = c['text'], c['mistakenFor']
    if p in ['ehr','vial','bottle','drops'] or (p=='pump' and i==7) or (p=='syringe' and i in [14,19]):
        field = {7:'rate units',14:'fill volumes',19:'syringe types',20:'product names',25:'strengths'}.get(i,'medication names')
        order = 'top to bottom' if p in ['ehr','syringe'] else 'left to right'
        prompt = f'Transcribe both {field} from {order}, separated by a vertical bar with one space on each side.'
        expected = a+' | '+b
    else:
        field = {
            'film':'identifier including its prefix', 'pacs':'identifier including its prefix',
            'pack':{3:'connector',5:'size',6:'expiry year',11:'lot number',24:'size'}.get(i),
            'pump':'large central display value', 'scale':'number on the syringe',
            'flow':'number at the indicator, without units',
            'syringe':'strength with units', 'meter':{
                4:'error code',16:'reading with units',28:'logbook result, without units'
            }.get(i,'reading without units')
        }.get(p, c['field']+' value')
        prompt = f'Transcribe only the {field}.'
        expected = a
    return prompt+' Preserve case, punctuation and spacing. Output only the transcription.', expected


def jobs(cases):
    for c in cases:
        for p in c['appearsIn']:
            prompt,expected = target(c,p)
            for font in FONTS + (['Candidate'] if c['id']=='maude-559503' else []):
                yield {'id':c['id'],'p':p,'font':font,'side':'a','prompt':prompt,'expected':expected}


SETUP = """
async ({cases,css,fonts})=>{
  window.casesById=new Map(cases.map(c=>[c.id,c]))
  window.packCSS=css
  await Promise.all(fonts.flatMap(f=>[400,700].map(w=>document.fonts.load(w+' 20px '+f,'ABC.123μ'))))
  await document.fonts.ready
}
"""

SHOW = """
async batch=>{
  for(const host of mounted)unmount(host)
  document.body.replaceChildren()
  for(const row of batch){
    const host=document.createElement('div')
    if(row.slot!=null)host.style.gridArea=(1+Math.floor(row.slot/4))+' / '+(1+row.slot%4)
    host.record={c:casesById.get(row.id),p:row.p}
    host.innerHTML='<div class="frame" data-place="'+row.p+'" style="--face:'+row.font+'"></div>'
    document.body.append(host)
    mount(host)
  }
  await document.fonts.ready
  const clipped=[]
  for(const host of document.querySelectorAll('.frame')){
    position(host)
    const root=host.shadowRoot
    if(!root.querySelector('[data-focus]'))throw Error('Missing target')
    let overflow=false
    const boxes=[]
    const scene=host.getBoundingClientRect()
    for(const target of root.querySelectorAll('[data-focus],[data-option]')){
      const r=target.getBoundingClientRect()
      const range=document.createRange()
      range.selectNodeContents(target.querySelector(':scope > span')||target)
      const ink=range.getBoundingClientRect()
      const parent=target.parentElement
      const right=getComputedStyle(parent).overflowX==='hidden'?Math.min(ink.right,parent.getBoundingClientRect().right):ink.right
      const nested=target.querySelector('[data-option]')
      const units=host.dataset.place==='meter' && target.hasAttribute('data-option')
      if(ink.width && (!nested || host.dataset.place==='meter') && (!units || host.parentNode.record.c.illustration===16))
        boxes.push([ink.left-scene.left,ink.top-scene.top,right-ink.left,ink.height].map(Math.round))
      for(let el=target;el;el=el.parentElement){
        if(['hidden','clip'].includes(getComputedStyle(el).overflowX)&&el.scrollWidth>el.clientWidth+1)overflow=true
      }
      if(r.left<scene.left-1||r.right>scene.right+1||r.top<scene.top-1||r.bottom>scene.bottom+1)
        throw Error('Target outside crop: '+host.parentNode.record.c.id+' '+host.dataset.place+' '+target.textContent)
    }
    clipped.push({overflow,boxes})
  }
  return clipped
}
"""


def save_batch(png, batch):
    sheet=Image.open(io.BytesIO(png)).convert('RGB')
    for i, row in enumerate(batch):
        slot=row.get('slot',i)
        x,y=slot%N*W,slot//N*H
        crop=sheet.crop((x,y,x+W,y+H))
        buf=io.BytesIO()
        crop.save(buf,format='WEBP',quality=84,method=3)
        decoded=Image.open(io.BytesIO(buf.getvalue())).convert('RGB')
        row['key']=hashlib.sha256(decoded.tobytes()).hexdigest()
        file=DEST/(row['key']+'.webp')
        if not file.exists():
            file.write_bytes(buf.getvalue())


async def worker(browser, cases, batches, output, bounds_only=False):
    page=await browser.new_page(viewport={'width':N*W,'height':N*H})
    await page.goto((SITE/'faces.css').resolve().as_uri())
    css=(SITE/'faces.css').read_text()
    if bounds_only:
        for weight,style in [(400,'Regular'),(700,'Bold')]:
            css+=f'@font-face{{font-family:Clinical;font-weight:{weight};src:url(Clinical-{style}.woff2)}}'
    await page.set_content(f"""<!doctype html><style>{css}
        body{{margin:0;display:grid;grid-template-columns:repeat({N},{W}px);grid-auto-rows:{H}px}}
        .frame{{position:relative;overflow:hidden;width:{W}px;height:{H}px;contain:strict}}
        </style><body></body>""")
    for name in ['records','products','devices','workstation','pack']:
        await page.add_script_tag(path=str(Path('scenes')/(name+'.js')))
    js=Path('scenes/compare.js').read_text()
    await page.add_script_tag(content=js[js.index('const esc='):js.index('const fonts=')]+
        js[js.index('const mounted='):js.index('function updateFonts')])
    await page.evaluate(SETUP,{'cases':cases,
                               'fonts':FONTS+['Candidate'],'css':Path('scenes/pack.css').read_text()})
    for batch in batches:
        clipped=await page.evaluate(SHOW,batch)
        for row,flag in zip(batch,clipped,strict=True):
            row['boxes']=flag['boxes']
            if flag['overflow']:row['clipped']=True
        if bounds_only:continue
        png=await page.screenshot()
        await asyncio.to_thread(save_batch,png,batch)
        for row in batch:
            print(json.dumps(row),file=output)
        output.flush()
    await page.close()


async def main():
    DEST.mkdir(exist_ok=True,parents=True)
    data=json.loads((SITE/'writing.json').read_text())
    cases=[c for c in data['cases'] if not c.get('synthetic')]
    rows=list(jobs(cases))
    assert rows
    batches=iter([rows[i:i+N*N] for i in range(0,len(rows),N*N)])
    async with async_playwright() as pw:
        browser=await pw.chromium.launch()
        with (DEST/'manifest.jsonl').open('w') as output:
            await asyncio.gather(*(worker(browser,cases,batches,output) for _ in range(4)))
        await browser.close()
    count=len({r['p'] for r in rows})
    sheet=Image.new('RGB',(W*4,H*((count+3)//4)))
    picked=set()
    for row in rows:
        if row['p'] in picked:
            continue
        i=len(picked)
        sheet.paste(Image.open(DEST/(row['key']+'.webp')),(i%4*W,i//4*H))
        picked.add(row['p'])
    sheet.save(DEST/'contact.png')
    print(len(rows),'renders;',len(set(r['key'] for r in rows)),'unique images')


if __name__=='__main__':
    asyncio.run(main())
