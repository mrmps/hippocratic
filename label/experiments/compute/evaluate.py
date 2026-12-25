from pathlib import Path
from io import BytesIO
import json
import uharfbuzz as hb
from PIL import Image
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

font=hb.Font(hb.Face(Path('SyntheticSix.ttf').read_bytes()))
tt=TTFont('SyntheticSix.ttf')
warning=tt.getGlyphID('warning')
for i in range(10):
    for j in range(10):
        assert tt['glyf'][f'd{i}'].coordinates == tt['glyf'][f'd{i}s{j}'].coordinates

def shape(s):
    b=hb.Buffer()
    b.add_str(s)
    b.guess_segment_properties()
    hb.shape(font,b)
    assert len(b.glyph_infos)==len(s)
    assert all(g.x_advance==560 and not g.x_offset and not g.y_offset for g in b.glyph_positions)
    return [g.cluster for g in b.glyph_infos if g.codepoint==warning]

def reference(s):
    values=[int(x) for x in s]
    return sum(sum(int(n) for n in str(v*(1+i%2))) for i,v in enumerate(values[::-1]))%10

assert shape('[123455][123456][123455]')==[15]
for n in range(20):
    if n!=6:
        assert shape('['+'1'*n+']')==[]
result={'harfbuzz':hb.version_string(),'eligible':1000000,'marked':0,'malformed_lengths':19}
for start in range(0,1000000,100):
    codes=[f'{i:06d}' for i in range(start,start+100)]
    expected=[8*j+7 for j,v in enumerate(codes) if reference(v)]
    actual=shape(''.join(f'[{v}]' for v in codes))
    assert actual==expected,(start,actual,expected)
    result['marked']+=len(actual)
with sync_playwright() as pw:
    chrome=next(Path.home().glob('Library/Caches/ms-playwright/chromium-1255/*/*.app/Contents/MacOS/Google Chrome for Testing'),None)
    b=pw.chromium.launch(executable_path=str(chrome) if chrome else None)
    p=b.new_page(viewport={'width':810,'height':700})
    p.goto(Path('Demo.html').resolve().as_uri())
    p.evaluate("document.fonts.ready")
    p.screenshot(path='demo.png', full_page=True)
    result['chromium']=b.version
    p.add_style_tag(content='span{position:fixed;top:0;left:0;background:white;display:none;width:220px;height:64px;line-height:64px;font-size:40px}')
    def capture(id):
        el=p.locator('#'+id)
        el.evaluate("s=>s.style.display='block'")
        image=Image.open(BytesIO(el.screenshot())).convert('L')
        el.evaluate("s=>s.style.display='none'")
        return image.crop((157,0,220,64)).tobytes()
    values={k:capture(k) for k in ['ok','bad','off','split']}
    assert values['bad']!=values['off']==values['split']==values['ok']
    result['browser_marker']={k:v==values['bad'] for k,v in values.items()}
Path('results.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
