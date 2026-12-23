"""Generate reviewable held-out comparisons from recorded model outputs."""
import csv
from html import escape
from pathlib import Path
from shutil import copyfile

site = Path('dist/room')
names = {'LiberationSans':'Liberation Sans','Hippocratic':'Hippocratic','Atkinson':'Atkinson',
         'Trial':'First ID trial','Flag':'First revision','Aligned':'Hippocratic ID'}
scenes = {'13':'Regular · 13 px','14':'Bold · 14 px, blur 0.45','16':'Regular · 16 px, blur 0.6'}
page = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hippocratic ID · Evaluation</title>
<link rel="stylesheet" href="faces.css"><link rel="stylesheet" href="compare.css">
<style>
main{max-width:1100px;margin:auto}h2{margin:24px 0 10px}h3{margin:18px 0 8px}
.matrix{display:grid;grid-template-columns:1.4fr repeat(4,1fr);gap:2px}
.matrix>*{background:#e9eee8;padding:12px 8px;overflow-wrap:anywhere}
.matrix b{color:white;background:#174c41}.matrix strong{background:#cde6d6}
.pairs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:12px}
article{padding:14px;background:white;border-radius:10px}article small{display:block}
article div{display:flex;align-items:center;justify-content:space-between;font-size:22px}
article em{font:14px system-ui;color:#5a716b}summary{cursor:pointer;color:#174c41;margin:14px 0}
@media(max-width:600px){.matrix>*{font-size:12px;padding:8px 3px}}
</style>
<header><a class="brand" href="./"><b>H</b> Hippocratic</a>
<a href="id.html">Try the font</a><a href="trial.html">Reading test</a><a href="HippocraticID.zip">Download kit ↓</a></header>
<main><h1>Reading unfamiliar codes</h1>
<p>We froze the final font and evaluated it on 48 new six-character codes. Each appeared at 18 px regular with slight blur and 22 px bold without blur. Each model received one image at a time. An exact match includes letter case.</p>
<p>The new candidate gives capital I room, adds a stronger diagonal to 1 and retains the dotted zero. The original ID trial has a wider I. The main Hippocratic font is unchanged.</p>
<p>These are machine readings on isolated, synthetic images. The two Qwen3.5 models share a family. Neither human performance nor clinical safety can be inferred from these scores.</p>''']


def rows(split,model):
    file = Path(f'vision/{split}-{model}.csv')
    copyfile(file,site/file.name)
    with file.open() as stream:
        return {(r['font'],r['text'],r['size']):r['read'] for r in csv.DictReader(stream)}


def score(data,face,size=None):
    values=[text==result for (name,text,s),result in data.items() if name==face and (size is None or s==size)]
    return f'{sum(values)} / {len(values)}'


page.append('<h2>Correct readings on new codes</h2><div class="matrix"><b>Model</b><b>Hippocratic</b><b>Atkinson</b><b>First ID trial</b><b>Hippocratic ID</b>')
models=[('2b','2B'),('08b','0.8B')]
for model,label in models:
    data=rows('confirmation',model)
    assert len(data)==384
    page.append(f'<span><a href="confirmation-{model}.csv">{label} ↓</a></span>')
    for face in ['Hippocratic','Atkinson','Trial','Aligned']:
        tag='strong' if face=='Aligned' else 'span'
        page.append(f'<{tag}>{score(data,face)}</{tag}>')
copyfile('vision/gaps.csv',site/'gaps.csv')
page.append('''</div><h2>How we chose the design</h2>
<p>We compared six revisions with the first ID trial on 32 codes. Four designs tied on combined accuracy. We chose Flag for its diagonal 1, dotted zero and compact I, then checked 64 different codes at smaller sizes.</p>
<p>At 11 and 13 px, some letters touched I in an integer-position raster check. The final design (Aligned) gives I 2.4% more space. It lost one exact reading per model on this smaller-size set. Some pairs involving 0 and 1 still touch at specific small sizes. <a href="gaps.csv">Inspect pixel gaps ↓</a></p>''')
for model,label in models:
    data = rows('evaluation',model)
    assert len(data)==960
    data.update(rows("aligned",model))
    assert len(data)==1152
    page.append(f'<h2>Qwen3.5 {label}</h2><div class="matrix"><b>Typeface</b><b>13 px clear</b><b>14 px bold blur</b><b>16 px blur</b><b>Total</b>')
    for face,name in names.items():
        tag='strong' if face=='Aligned' else 'span'
        for value in [name,*[score(data,face,size) for size in scenes],score(data,face)]:
            page.append(f'<{tag}>{value}</{tag}>')
    page.append('</div>')
    changes=[[],[]]
    for (face,text,size),read in sorted(data.items()):
        if face!='Aligned':
            continue
        old=data['Trial',text,size]
        if (read==text)==(old==text):
            continue
        changes[int(read==text)].append(f'''<article><small>{scenes[size]}</small>
          <div style="font-family:Candidate">{text}<em>Expected</em></div>
          <div style="font-family:IDTrial">{escape(old)}<em>First trial read</em></div>
          <div style="font-family:Candidate">{escape(read)}<em>Candidate read</em></div></article>''')
    page.append(f'<p>Compared with the first ID trial · {len(changes[1])} fixed · {len(changes[0])} newly wrong. <a href="evaluation-{model}.csv">Earlier data ↓</a> · <a href="aligned-{model}.csv">Final data ↓</a></p>')
    for title,items in zip(['New errors','Corrected readings'],changes):
        if items:
            page.append(f'<details><summary>{title} ({len(items)})</summary><div class="pairs">{"".join(items)}</div></details>')
    discovery=rows('discovery',model)
    assert len(discovery)==448
    page.append('<details><summary>Earlier design selection</summary>')
    for face in ['Trial','Compact','Open','Flag','Wide','Cut','Plain']:
        page.append(f'<div>{face} {"(selected)" if face=="Flag" else ""} · {score(discovery,face)}</div>')
    page.append(f'<a href="discovery-{model}.csv">Selection data ↓</a></details>')
page.append('''<footer>Each smaller-size condition includes 48 codes constructed around O/0 and I/1 plus 16 comparison codes. These are repeated observations of the same strings. Blurs are Gaussian radii in source pixels. The model receives a 3× enlargement. The tables show counts, not probabilities. <a href="models.json">Model revisions and prompt</a></footer></main></html>''')
(site/'id-results.html').write_text('\n'.join(page))
