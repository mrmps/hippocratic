"""Verify the served tables, including every displayed transcription and image bundle."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

root = sys.argv[1].rstrip('/')+'/'
out = Path('dist/table-check')
out.mkdir(exist_ok=True)
PIXELS = """async()=>{
 const {rows}=await (await fetch(document.querySelector('script[data-manifest]')?.dataset.manifest||'bench.json')).json()
 const checked=new Set(),errors=[]
 const canvas=document.createElement('canvas')
 canvas.width=320;canvas.height=160
 const ctx=canvas.getContext('2d',{willReadFrequently:true})
 const rgb=new Uint8Array(320*160*3)
 for(const [id,p,f,s] of rows){
  const result=Bench.get(id,p,f,s)
  if(checked.has(result.key))continue
  await Bench.paint(canvas,result)
  const data=ctx.getImageData(0,0,320,160).data
  for(let i=0,j=0;i<data.length;i+=4){
    rgb[j++]=data[i];rgb[j++]=data[i+1];rgb[j++]=data[i+2]
  }
  const sum=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',rgb)),v=>v.toString(16).padStart(2,'0')).join('')
  if(sum!==result.key)errors.push([id,p,f,s])
  checked.add(result.key)
 }
 return [checked.size,errors.length,errors.slice(0,5)]
}"""

CHECK = """ids=>{
  const checked=new Set()
  for(const tr of document.querySelectorAll('tbody tr')){
    const {c,p}=ids?tr.entry:tr.record
    for(const td of tr.querySelectorAll('td')){
      const col=document.querySelectorAll('thead select')[td.cellIndex-1].value
      const font=col==='Auto'?(c.synthetic||c.id==='maude-559503'?'Candidate':'Hippocratic'):col
      const shots=td.querySelectorAll('.shot')
      if(shots.length!==(c.synthetic?2:1)||!td.querySelector('.sample,.live'))throw Error('Missing sample '+c.id)
      for(const shot of shots){
        const side=shot.dataset.side
        const r=Bench.get(c.id,p,font,side)
        const wrap=shot.parentNode
        if(!r||r.key!==(shot.result||shot.reading).key||wrap.querySelector('.expected code').textContent!==r.expected)
          throw Error('Wrong image or target '+c.id)
        const labels=wrap.querySelectorAll('.readout code')
        for(const [i,value] of [r.small,r.large].entries()){
          if(typeof value!=='string'||labels[i].textContent!==(value||'(empty)'))throw Error('Wrong prediction '+c.id)
        }
        checked.add([c.id,p,font,side].join('~'))
      }
    }
  }
  return checked.size
}"""

report = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    errors = []
    for ids in [True,False]:
        path = 'id.html' if ids else ''
        name = 'id' if ids else 'clinical'
        for width in [1360,390]:
            page = browser.new_page(viewport={'width':width,'height':1050})
            page.on('pageerror',lambda exc:errors.append(str(exc)))
            page.goto(root+path)
            page.wait_for_selector('tbody tr:first-child canvas[data-key]')
            page.wait_for_selector('tbody tr:first-child .target-box')
            assert page.locator('thead select').count()==4
            assert page.locator('tbody tr').count()==(874 if ids else 1457)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert page.evaluate(CHECK,ids)==(6992 if ids else 9324)
            page.screenshot(path=out/f'{name}-{width}.png')
            if width==1360:
                if ids:
                    report['pixels']=page.evaluate(PIXELS)
                    assert report['pixels'][0]>=7649 and report['pixels'][1]==0,report
                    page.locator('thead select').nth(2).select_option('Inter')
                    page.locator('thead select').nth(3).select_option('Atkinson')
                    assert page.evaluate(CHECK,ids)==6992
                else:
                    for font in ['Hippocratic','Inter','Atkinson']:
                        page.select_option('#right',font)
                        assert page.evaluate(CHECK,ids)==9324
                    page.select_option('#right','Auto')
            page.locator('tbody tr').last.scroll_into_view_if_needed()
            page.wait_for_selector('tbody tr:last-child canvas[data-key]')
            for outcome in ['win','loss']:
                page.click(f'button[data-result="{outcome}"]')
                page.wait_for_selector('tbody tr:first-child canvas[data-key]')
                assert page.evaluate("""k=>[...document.querySelectorAll('tbody tr')].every(
                    tr=>tr.cells[2].querySelector('.readout[data-result='+k+']'))""",outcome)
                report[name+'-'+outcome]=page.locator('tbody tr').count()
                page.screenshot(path=out/f'{name}-{width}-{outcome}.png')
            page.select_option('#model','large')
            assert page.locator('tbody tr').count()
            if not ids:
                page.goto(root+'?scope=source&left=Hippocratic&right=Clinical')
                page.wait_for_selector('tbody tr:first-child canvas[data-key]')
                assert page.locator('tbody tr').count()==583
                assert page.evaluate(CHECK,False)==2332
                assert page.evaluate("document.fonts.check('20px Clinical')&&document.documentElement.scrollWidth<=innerWidth")
                assert page.inner_text('#against')=='Hippocratic Clinical vs Hippocratic'
                page.screenshot(path=out/f'cut-{width}.png')
                for split,number in [('held',142),('search',441),('',583)]:
                    page.select_option('#split',split)
                    assert page.locator('tbody tr').count()==number
                for outcome in ['win','loss']:
                    page.click(f'button[data-result="{outcome}"]')
                    page.wait_for_selector('tbody tr:first-child canvas[data-key]')
                    assert page.evaluate('''k=>[...document.querySelectorAll('tbody tr')].every(
                        tr=>tr.cells[2].querySelector('.readout[data-result='+k+']'))''',outcome)
                    page.screenshot(path=out/f'cut-{width}-{outcome}.png')
                page.click('button[data-result=""]')
                page.select_option('#scope','all')
                assert page.locator('tbody tr').count()==1457
            page.close()
    for width in (1360,390):
        page=browser.new_page(viewport={'width':width,'height':1000})
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(root+'signals.html')
        page.wait_for_selector('canvas[data-key]')
        assert page.locator('tbody tr').count()==128
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.wait_for_selector('tbody tr:first-child .zoom')
        assert page.locator('tbody tr:first-child .target-box').count()==6
        assert page.evaluate('''()=>[...document.querySelectorAll('tbody tr')].every(tr=>{
            const truth=tr.querySelector('th code').textContent
            return tr.cells.length===7&&[...tr.querySelectorAll('td')].every(td=>{
                const r=td.querySelector('.shot').reading
                return r.expected===truth&&td.querySelector('.sample').textContent===truth&&
                  [...td.querySelectorAll('.readout code')].every((c,i)=>c.textContent===([r.small,r.large][i]||'(empty)'))
            })
        })''')
        assert '204 of 256' in page.inner_text('#plot')
        assert '159 of 256' in page.inner_text('#plot')
        page.screenshot(path=out/f'signals-{width}.png')
        page.click('button[data-result="loss"]')
        assert page.locator('tbody tr').count()==3
        page.select_option('#reference','Inter')
        assert '45 fewer' in page.inner_text('#status')
        page.select_option('#set','source')
        page.wait_for_selector('canvas[data-key]')
        assert page.locator('tbody tr').count()==4
        if width==1360:
            report['signals']=page.evaluate(PIXELS)
            assert report['signals'][0]==792 and report['signals'][1]==0
            for family in ['Signals','Clinical']:
                if family=='Clinical':
                    page.goto(root+'?scope=source&left=Hippocratic&right=Clinical&split=held')
                    page.wait_for_selector('canvas[data-key]')
                    assert page.locator('tbody tr').count()==142
                with page.expect_download() as download:
                    page.click(f'a[href="{family}.zip"]')
                with ZipFile(download.value.path()) as z:
                    assert len(z.namelist())==7
                    for file in z.namelist():
                        assert z.read(file)==(Path('fonts')/family.lower()/file).read_bytes()
        page.close()
    browser.close()
    assert not errors,errors
(out/'report.json').write_text(json.dumps(report,indent=2))
print(report)
