from fontTools.ttLib import TTFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from playwright.sync_api import sync_playwright
from pathlib import Path
from base64 import b64encode
from io import BytesIO
f=TTFont('/Applications/ChatGPT.app/Contents/Resources/standard_fonts/LiberationSans-Regular.ttf')
del f['GSUB']
addOpenTypeFeaturesFromString(f,"@num=[zero one two three four five six seven eight nine]; feature calt { sub period' @num by bullet; } calt;",tables=['GSUB'])
buf=BytesIO()
f.save(buf)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=str(next(Path.home().glob('Library/Caches/ms-playwright/chromium-1255/*/*.app/Contents/MacOS/Google Chrome for Testing'))))
    p=b.new_page()
    p.set_content('<style>@font-face{font-family:Probe;src:url(data:font/ttf;base64,'+b64encode(buf.getvalue()).decode()+')}span{font:40px Probe}</style><span>0.5</span><br><span>0.5</span><br><span>0.<i style="font:40px Arial">5</i></span>')
    p.evaluate('document.fonts.ready')
    spans=p.locator('span')
    spans.nth(1).evaluate("""s=>s.style.fontFeatureSettings='"calt" 0'""")
    print(p.evaluate("""()=>[...document.querySelectorAll("span")].map(s=>{let r=new Range();r.setStart(s.firstChild,1);r.setEnd(s.firstChild,2);return [s.textContent,r.getBoundingClientRect().width]})"""))
