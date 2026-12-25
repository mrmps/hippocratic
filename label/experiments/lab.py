from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from playwright.sync_api import sync_playwright
from pathlib import Path
from base64 import b64encode
import json, math, io
def dot(d):
    fb=FontBuilder(2048,isTTF=True)
    fb.setupGlyphOrder(['.notdef','period'])
    fb.setupCharacterMap({46:'period'})
    p=TTGlyphPen(None)
    blank=p.glyph()
    for i in range(32):
        a=-math.pi*i/16
        (p.lineTo if i else p.moveTo)((round(284+d/2*math.cos(a)),round(d/2*(1+math.sin(a)))))
    p.closePath()
    fb.setupGlyf({'.notdef':blank,'period':p.glyph()})
    fb.setupHorizontalMetrics({'.notdef':(569,0),'period':(569,284-d//2)})
    fb.setupHorizontalHeader(ascent=1854,descent=-434)
    fb.setupNameTable({'familyName':f'Dot{d}','styleName':'Regular'})
    fb.setupOS2(sTypoAscender=1854,sTypoDescender=-434,usWinAscent=1854,usWinDescent=434)
    fb.setupPost()
    buf=io.BytesIO()
    fb.save(buf)
    return f'@font-face{{font-family:D{d};src:url(data:font/ttf;base64,{b64encode(buf.getvalue()).decode()});unicode-range:U+002E}}'
css=''.join(dot(d) for d in range(240,521,40))
with sync_playwright() as pw:
    chrome=next(Path.home().glob('Library/Caches/ms-playwright/chromium-1255/*/*.app/Contents/MacOS/Google Chrome for Testing'))
    b=pw.chromium.launch(executable_path=str(chrome))
    page=b.new_page()
    page.set_content('<style>'+css+'</style>')
    results=page.evaluate('''async()=>{
    const c=document.createElement("canvas");c.width=68;c.height=32
    const ctx=c.getContext("2d",{willReadFrequently:true})
    const rows=[]
    function draw(s,x){
      ctx.clearRect(0,0,68,32);ctx.fillText(s,x,23)
      return ctx.getImageData(0,0,68,32).data
    }
    const el=document.createElement('span');el.style.cssText='display:inline-block;white-space:pre';document.body.append(el)
    for(const d of [0,240,280,320,360,400,440,480,520]){
      const face=d?'D'+d+',Arial':'Arial'
      await document.fonts.load('16px '+face,'1.5')
      for(const size of [10,11,12,13,14,15,16,18]){
        let lost=[0,0,0],touch=0,changed=0,n=0,widths=[]
        for(let i=0;i<100;i++){
          const v=Math.floor(i/10)+'.'+i%10
          el.textContent=v;el.style.font=size+'px Arial';let w=el.getBoundingClientRect()
          ctx.font=el.style.font=size+'px '+face
          let w2=el.getBoundingClientRect()
          if(w.width!==w2.width||w.height!==w2.height)changed++
          for(const x of [3,3.25,3.5,3.75]){
            const a=draw(v,x),z=draw(v.replace('.',' '),x)
            let peak=0,merge=false
            for(let k=3;k<a.length;k+=4){
              if(a[k]<=z[k])continue
              peak=Math.max(peak,a[k]-z[k])
              if(a[k]-z[k]>=128 && [4,-4,272,-272].some(t=>z[k+t]>=128))merge=true
            }
            ;[128,192,230].forEach((t,j)=>lost[j]+=+(peak<t))
            touch+=+merge;n++
          }
        }
        rows.push({d,size,n,lost,touch,changed})
      }
    }
    return rows
    }''')
    Path('metrics.json').write_text(json.dumps(dict(browser=b.version,rows=results),indent=2))
    for d in sorted(set(r['d'] for r in results)):
        a=[r for r in results if r['d']==d]
        print(d,[sum(r['lost'][j] for r in a) for j in range(3)],sum(r['touch'] for r in a),sum(r['changed'] for r in a))
    Path('dots.css').write_text(css)
