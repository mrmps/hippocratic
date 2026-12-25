from pathlib import Path
from playwright.sync_api import sync_playwright
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from base64 import b64encode
import math,io,json,random,sys,concurrent.futures
root=Path(__file__).resolve().parent
out=root/'out'
out.mkdir(exist_ok=True)
cache=Path.home()/'Library/Caches/ms-playwright'
def browser(p,e):
    pattern={'chromium':'chromium-1255/*/*.app/Contents/MacOS/Google Chrome for Testing','webkit':'webkit-2388/pw_run.sh','firefox':'firefox-1589/firefox/Nightly.app/Contents/MacOS/firefox'}[e]
    return getattr(p,e).launch(executable_path=str(next(cache.glob(pattern),getattr(p,e).executable_path)))
def build(w,h,y,power):
    fb=FontBuilder(2048,isTTF=True)
    fb.setupGlyphOrder(['.notdef','period'])
    fb.setupCharacterMap({46:'period'})
    pen=TTGlyphPen(None)
    blank=pen.glyph()
    def curve(x):return math.copysign(abs(x)**(2/power),x)
    for i in range(48):
        a=-math.pi*i/24
        (pen.lineTo if i else pen.moveTo)((round(284+w/2*curve(math.cos(a))),round(y+h/2*(1+curve(math.sin(a))))))
    pen.closePath()
    fb.setupGlyf({'.notdef':blank,'period':pen.glyph()})
    fb.setupHorizontalMetrics({'.notdef':(569,0),'period':(569,284-w//2)})
    fb.setupHorizontalHeader(ascent=1854,descent=-434)
    fb.setupNameTable({'familyName':'Hippocratic Decimal','styleName':'Regular','psName':'HippocraticDecimal-Regular','fullName':'Hippocratic Decimal','version':'Version 0.1'})
    fb.setupOS2(sTypoAscender=1854,sTypoDescender=-434,usWinAscent=1854,usWinDescent=434)
    fb.setupPost()
    fb.font.recalcTimestamp=False
    fb.font['head'].created=fb.font['head'].modified=3800000000
    buf=io.BytesIO();fb.save(buf)
    return buf.getvalue()
def encoded(v):return b64encode(build(*v)).decode() if v else ''
pairs=random.Random(117).sample(range(100),100)
def evaluate(page,designs,hold=False):
    args=dict(sizes=[10,12,14,16,18] if not hold else [11,13,14.67,15,17,19,21], phases=[0,.5] if not hold else [.125,.375,.625,.875],pairs=pairs[70:] if hold else pairs[:70])
    rows=page.evaluate((root/'raster.js').read_text(),dict(fonts={k:encoded(v) for k,v in designs.items()},**args))
    ans=[]
    for k,v in designs.items():
        rr=[r for r in rows if r['name']==k]
        s={f:sum(r[f] for r in rr) for f in rr[0] if f not in ('name','px')}
        s['score']=round(100*(s['changed']+s['shift']+s['touch'])+(2*s['weak']+s['erased']+s['blurLoss']+2*s['near']+2*s['ink'])/s['n'],7)
        ans.append(dict(name=k,design=v,**s,bySize=rr))
    return ans
def train():
    with sync_playwright() as p:
        b=browser(p,'chromium');page=b.new_page(no_viewport=True)
        seed=[(w,h,y,q) for w in (300,360,400,440,480) for h in (320,400,480) for y in (0,48) for q in (2,4) if .8<=w/h<=1.25]
        base=evaluate(page,{'Arial':None,'Old':(400,400,0,2)})
        seen={}
        for step in (40,20,10):
            new=[v for v in sorted(set(seed)) if v not in seen]
            rows=evaluate(page,{'F'+str(i):v for i,v in enumerate(new)})
            for r in rows:seen[r['design']]=r
            best=sorted(seen.values(),key=lambda r:r['score'])[:4]
            print(step,len(seen),[(r['design'],r['score']) for r in best],flush=True)
            seed=[]
            for r in best:
                for j in range(4):
                    for sign in [-1,1]:
                        v=list(r['design']);v[j]+=sign*(step if j!=3 else 1)
                        w,h,y,q=v
                        if 280<=w<=500 and 300<=h<=500 and 0<=y<=80 and 2<=q<=5 and .85<=w/h<=1.15:seed.append(tuple(v))
        win=best[0]['design']
        (out/'train.json').write_text(json.dumps(dict(browser=b.version,baseline=base,search=list(seen.values()),winner=win)))
        (out/'Hippocratic.ttf').write_bytes(build(*win))
def validate(e):
    v=json.loads((out/'train.json').read_text())['winner']
    with sync_playwright() as p:
        b=browser(p,e);page=b.new_page(no_viewport=True)
        results=evaluate(page,{'Arial':None,'Old':(400,400,0,2),'Winner':v},True)
        (out/(e+'.json')).write_text(json.dumps(dict(browser=b.version,results=results),indent=2))
        print(e,[[r[f] for f in ('name','n','weak','erased','blurLoss','touch','near','shift','changed')] for r in results],flush=True)
if __name__=='__main__':
    if 'validate' not in sys.argv:train()
    with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(validate,['chromium','webkit','firefox']))
