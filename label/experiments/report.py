from climb import *
train=json.loads((out/'train.json').read_text())
assert build(*train['winner'])==(out/'Hippocratic.ttf').read_bytes()
table=''
for name in ('chromium','firefox','webkit'):
    r=json.loads((out/(name+'.json')).read_text())
    layout=json.loads((out/(name+'-layout.json')).read_text())
    assert layout['strings']==300000 and not layout['layoutChanges'] and not layout['widthChanges']
    for label,row in zip(('Arial','Previous','Selected'),r['results']):
        table+='<tr><td>'+name.capitalize()+'</td><td>'+label+'</td>'+''.join(f'<td>{row[k]}</td>' for k in ['weak','erased','blurLoss','touch','near'])+'</tr>'
    w=r['results'][2]
    assert w['n']==840 and w['design']==train['winner'] and not any(w[k] for k in ['touch','changed','shift'])
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Hippocratic Decimal</title>
<style>@font-face{font-family:Dot;src:url(data:font/ttf;base64,FONT);unicode-range:U+002E}
body{background:#f5f5ef;color:#173933;font:16px/1.55 system-ui;margin:6vh auto;padding:0 18px 4em;max-width:890px}h1,h2{font:normal 52px Georgia;letter-spacing:-.04em;margin:1em 0 11px}h2{font-size:32px}a{color:#08614e}nav{display:flex;gap:10px;flex-wrap:wrap;margin:24px 0}nav a{background:#164e42;color:white;padding:10px 18px;border-radius:8px;text-decoration:none}section{background:white;padding:18px;border-radius:14px;overflow:auto}#sheet{display:grid;grid-template-columns:120px 1fr 1fr;align-items:center;gap:10px;min-width:540px}canvas{image-rendering:pixelated;width:100%;max-width:330px}table{border-collapse:collapse;width:100%;white-space:nowrap}th,td{padding:6px;text-align:right}td:first-child,td:nth-child(2),th:first-child,th:nth-child(2){text-align:left}tr:nth-child(3n+1){background:#e2f1e8}small{color:#49625c}p{max-width:780px}</style>
<h1>Hippocratic Decimal</h1>
<p>One redesigned point for Arial numeric fields. This is a rendering experiment. Clinical benefit remains unmeasured.</p>
<nav><a href="human/Trial.html">Take the reading trial</a><a href="field/probe.html">Check this device</a><a href="compute/Demo.html">Try the checksum font</a></nav>
<section><div id=sheet><b>11 px</b><b>Original pixels</b><b>Threshold · 192 / 255</b></div>
<small id=note>Loading local Arial…</small></section>
<h2>Held-out rendering results</h2>
<p>Each row covers 840 renderings. Lower counts are better. The selected dot survives simulated ink loss, but its edges also get closer to the digits. That tradeoff needs human testing.</p>
<section><table><tr><th>Engine</th><th>Design</th><th>Loss 192</th><th>Loss 230</th><th>Blur loss</th><th>Touch</th><th>Near</th></tr>TABLE</table></section>
<p>Loss counts strings with no isolated decimal pixel at or above the indicated alpha. Blur uses a five-point filter and a cutoff of 160. Touch counts four-neighbor contact at 128. Near uses a stricter separation check at 64. All tests use regular Arial on macOS.</p>
<h2>How to judge the result</h2>
<p>Compare exact fixed-time transcription errors within each participant. Check omissions, invented decimals on whole numbers, reading time and exclusions separately. A lower raster loss alone cannot clear a design for patient care.</p>
<a href="out/Hippocratic.ttf">Research font</a> · <a href="out/train.json">Search history</a> · <a href="field/adoption.md">Pilot design</a> · <a href="compute/pathways.txt">Further experiments</a>
<script>
(async()=>{
try{
const face=await new FontFace('Base','local("Arial")').load();document.fonts.add(face)
await document.fonts.load('11px Dot','.')
for(const font of ['Base','Dot,Base']){
const label=document.createElement('b');label.textContent=font==='Base'?'Arial':'Selected';sheet.append(label)
for(const t of [0,192]){
 const c=document.createElement('canvas');c.width=40;c.height=14
 const a=c.getContext('2d');a.font='11px '+font;a.fillText('0.5',10.375,11)
 if(t){const img=a.getImageData(0,0,40,14);for(let i=3;i<img.data.length;i+=4)img.data[i]=img.data[i]>=t?255:0;a.putImageData(img,0,0)}
 sheet.append(c)
}}
note.textContent='Magnified live rendering of 0.5 in this browser. Results vary by device.'
}catch{note.textContent='Local Arial unavailable. Use a desktop with Arial.'}
})()
</script>""".replace('FONT',encoded(train['winner'])).replace('TABLE',table)
(root/'Lab.html').write_text(html)
with sync_playwright() as p:
    b=browser(p,'chromium');page=b.new_page(viewport={'width':1000,'height':1200})
    page.goto((root/'Lab.html').as_uri());page.wait_for_selector('canvas')
    page.locator('section').first.screenshot(path=out/'sample.png')
    for href in page.locator('a').evaluate_all('els=>els.map(a=>a.getAttribute("href"))'):assert (root/href).exists()
