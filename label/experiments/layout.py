from climb import *
def run(e):
    with sync_playwright() as p:
        b=browser(p,e)
        page=b.new_page(no_viewport=True)
        results=page.evaluate("""async src=>{
        const arial=await new FontFace('Base','local("Arial")').load()
        document.fonts.add(arial)
        const dot=await new FontFace('Dot','url(data:font/ttf;base64,'+src+')',{unicodeRange:'U+002E'}).load()
        document.fonts.add(dot)
        const a=document.createElement('canvas').getContext('2d'),b=document.createElement('canvas').getContext('2d')
        const report={strings:0,widthChanges:0,maxDelta:0,dom:0,layoutChanges:0,examples:[]}
        const units=['mg','mL','mcg','mg/mL','units']
        for(const px of [12,14.667,16]){
          a.font=px+'px Base';b.font=px+'px Dot,Base'
          const batch=[]
          for(let i=0;i<100000;i++){
            const s=(i%2?'':'0')+Math.floor(i/1000)+'.'+String(i%1000).padStart(3,'0')+' '+units[i%5]
            const diff=Math.abs(a.measureText(s).width-b.measureText(s).width)
            report.strings++
            if(diff>0.001){
              report.widthChanges++
              report.maxDelta=Math.max(report.maxDelta,diff)
              if(report.examples.length<4)report.examples.push({s,px,diff})
            }
            if(i%101===0){
              const row=[]
              for(const family of ['Base','Dot,Base']){
                const el=document.createElement('div')
                el.style.cssText='position:absolute;left:0;top:0;font:'+px+'px '+family+';width:'+(50+i%60)+'px;overflow-wrap:anywhere'
                el.textContent=s;document.body.append(el);row.push(el)
              }
              batch.push(row)
            }
          }
          const boxes=el=>{
            const range=new Range();range.selectNodeContents(el)
            return [...range.getClientRects()].reduce((lines,r)=>{
              const y=(r.top-el.getBoundingClientRect().top).toFixed(2)
              lines[y]=Math.max(lines[y]||0,r.right)
              return lines
            },{height:el.offsetHeight})
          }
          for(const [x,y] of batch){
            report.dom++
            if(JSON.stringify(boxes(x))!==JSON.stringify(boxes(y))){report.layoutChanges++;if(report.examples.length<3)report.examples.push([x.textContent,boxes(x),boxes(y)])}
          }
          document.body.replaceChildren()
        }
        return report
        }""",b64encode((out/'Hippocratic.ttf').read_bytes()).decode())
        print(e,results,flush=True)
        (out/(e+'-layout.json')).write_text(json.dumps(results,indent=2))
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(run,['chromium','webkit','firefox']))
