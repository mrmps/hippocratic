from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=str(next(Path.home().glob('Library/Caches/ms-playwright/chromium-1255/*/*.app/Contents/MacOS/Google Chrome for Testing'))))
    p=b.new_page(viewport={'width':740,'height':270})
    p.goto(Path('index.html').resolve().as_uri())
    p.evaluate("""async()=>{
    await document.fonts.load('12px D400','.')
    document.body.style='margin:0;padding:0;max-width:none;background:white'
    document.body.innerHTML='<div style="padding:18px 28px;display:grid;grid-template-columns:150px 260px 260px;gap:10px;align-items:center"><div></div><b>Original raster</b><b>Threshold at 192 / 255</b></div>'
    const g=document.querySelector('div')
    function render(face,x,th){
      let c=document.createElement('canvas'); c.width=36;c.height=14;c.style='width:252px;image-rendering:pixelated'
      const ctx=c.getContext('2d');ctx.font='12px '+face;ctx.fillText('1.5',x,11)
      if(th){
        let im=ctx.getImageData(0,0,36,14),n=0
        for(let k=3;k<im.data.length;k+=4){if(im.data[k]>=192)n++;im.data[k]=im.data[k]>=192?255:0}
        ctx.putImageData(im,0,0);c.n=n
      }
      return c
    }
    let x=[7,7.25,7.5,7.75].find(x=>render('Arial',x,true).n<render('D400,Arial',x,true).n-2)
    if(x===undefined)x=7
    for(let f of ['Arial','D400,Arial']){let l=document.createElement('div');l.textContent=f==='Arial'?'Arial':'Candidate 400';g.append(l,render(f,x,false),render(f,x,true))}
    }""")
    p.screenshot(path='comparison.png')
