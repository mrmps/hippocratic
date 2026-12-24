"""Build offline evidence from prepared Next assets and the locked Nova benchmark."""
import csv
import hashlib
import io
import json
import zipfile
from html import escape
from pathlib import Path

from PIL import Image

PUBLIC = Path('web/public')
MODELS = ['Qwen3.5-0.8B', 'Qwen3.5-2B']
FONTS = ['Inter', 'Nova']
STYLE = """
*{box-sizing:border-box}
body{margin:auto;max-width:1240px;padding:3vw;font:16px/1.5 system-ui;color:#14212c}
h1{font-size:clamp(28px,4vw,48px);line-height:1.12;letter-spacing:-.045em;margin-bottom:10px}
p{max-width:80ch}a{color:#075990}h2{font-size:20px;margin:0}
table{border-collapse:collapse;width:100%;max-width:700px}
th,td{padding:7px;text-align:right;border-bottom:1px solid #dae1e3}
th:first-child,td:first-child{text-align:left}
article,header{display:grid;grid-template-columns:24% 38% 38%;break-inside:avoid}
header{position:sticky;top:0;background:#fff;z-index:1;border-bottom:1px solid #8b9da9}
section,header b{padding:14px 10px;min-width:0;overflow-wrap:anywhere}
article{border-bottom:1px solid #bdcbd1}
.scene{position:relative}
img{display:block;width:100%;border-radius:6px}
.scene span{position:absolute;outline:2px solid #ec5200;box-shadow:0 0 0 3px white;border-radius:3px}
.inputs{display:flex;gap:4px;margin:10px 0;justify-content:center}
.inputs img{width:100%;max-width:256px;min-width:0;object-fit:contain}
code{font:600 15px/1.4 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
small{font-size:13px;color:#526273}
.reading{display:grid;grid-template-columns:48px 1fr;gap:6px;padding:6px;border-radius:5px}
.miss{background:#fff0e8;color:#832300}
.win{color:#096643}.loss{color:#a12e00}
article p{font-size:14px;margin:8px 0}
article h2{margin:5px 0}
@media(max-width:720px){
article,header{grid-template-columns:repeat(2,minmax(0,1fr))}
header b:first-child{display:none}section:first-child{grid-column:1/-1}
section,header b{padding:9px 5px}.inputs,.reading{display:block}
code{font-size:13px}.inputs img{margin:3px 0}th,td{font-size:13px;padding:4px}}
@media print{header{position:static}body{font-size:12px}article{break-inside:avoid}}
"""


def images(row, files, folder=PUBLIC):
    digest = row['scene_rgb_sha256']
    name = f'scenes/{digest}.webp'
    files[name] = (folder / name).read_bytes()
    scene = Image.open(io.BytesIO(files[name])).convert('RGB')
    assert scene.size == (320, 160) and hashlib.sha256(scene.tobytes()).hexdigest() == digest
    markers, inputs, tokens = [], [], []
    for x, y, w, h in json.loads(row['boxes_xywh']):
        assert 0 <= x < x+w <= 320 and 0 <= y < y+h <= 160
        markers.append(f'<span style="left:{x/3.2}%;top:{y/1.6}%;width:{w/3.2}%;height:{h/1.6}%"></span>')
        scale = min(248/w, 60/h)
        crop = scene.crop((x, y, x+w, y+h)).resize((round(w*scale), round(h*scale)), Image.Resampling.BICUBIC)
        pad = Image.new('RGB', (256, 64), crop.getpixel((0, 0)))
        pad.paste(crop, ((256-crop.width)//2, (64-crop.height)//2))
        token = hashlib.sha256(row['prompt'].encode()+pad.tobytes()).hexdigest()
        tokens.append(token)
        buf = io.BytesIO()
        pad.save(buf, 'PNG')
        files[f'inputs/{token}.png'] = buf.getvalue()
        inputs.append(f'<img alt="Model input" src="inputs/{token}.png">')
    row['input_tokens'] = ' '.join(tokens)
    return (f'<div class="scene"><img alt="{row["font"]} scene" src="{name}">{"".join(markers)}</div>'
            f'<div class="inputs">{"".join(inputs)}</div>')


def build():
    data = json.loads((PUBLIC/'writing.json').read_text())
    cases = {c['id']: c for c in data['cases']}
    run = json.loads(Path('vision/nova-results.json').read_text())
    assert run['winner'] == 'V32'
    padding = Path('artifacts/interlab/padding.csv').read_bytes()
    sanity = {(r['case'], r['setting'], r['font'], r['model']): r
              for r in csv.DictReader(io.StringIO(padding.decode()))}
    files = {'padding.csv': padding}
    pairs = {}
    with (PUBLIC/'crops.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            if row['font'] not in FONTS or row['case'] not in run['held']:
                continue
            pair = pairs.setdefault((row['case'], row['setting']), {})
            assert row['scored'] == 'true' and row['font'] not in pair
            pair[row['font']] = row
    assert {c for c, _ in pairs} == set(run['held']) and len(pairs) == 142
    scores = [[0, 0, 0, 0] for _ in MODELS]
    articles = []
    for (case, setting), pair in pairs.items():
        item = cases[case]
        assert item['source'].startswith('https://')
        target = pair['Inter']['expected']
        assert pair['Nova']['expected'] == target
        assert target in [item['text'], item['text']+' | '+item['mistakenFor']]
        outcomes = []
        for model, counts in zip(MODELS, scores):
            a, b = [int(pair[font][model] == target) for font in FONTS]
            for i, delta in enumerate([a, b, b > a, a > b]):
                counts[i] += delta
            outcomes.append('Nova win' if b>a else 'Nova loss' if b<a else 'Both exact' if a else 'Both missed')
        columns = []
        for font in FONTS:
            row = pair[font]
            row.update(source=item['source'], alternate=item['mistakenFor'], summary=item['summary'])
            column = images(row, files)
            for model in MODELS:
                label = model.split('-')[1]
                reference = sanity[case, setting, font, label]
                assert (target, row[model], row['scene_rgb_sha256']) == (
                    reference['target'], reference['original'], reference['scene'])
                css = 'miss' if row[model] != target else ''
                column += f'<div class="reading {css}"><small>{label}</small><code>{escape(row[model])}</code></div>'
            columns.append('<section>'+column+'</section>')
        result = 'Nova loss' if 'Nova loss' in outcomes else 'Nova win' if 'Nova win' in outcomes else (
            'Both missed' if 'Both missed' in outcomes else 'Both exact')
        rank = ['Nova loss', 'Nova win', 'Both missed', 'Both exact'].index(result)
        badge = ' · '.join(f'{m.split("-")[1]} {o}' for m, o in zip(MODELS, outcomes) if o!='Both exact')
        desc = f"""<section><small>{escape(data['settings'][setting])} · {escape(item['kind'])}</small>
<h2><code>{escape(target)}</code></h2>
<b class="{'loss' if rank==0 else 'win' if rank==1 else ''}">{badge or 'Both exact'}</b>
<p>Contrast · <code>{escape(item['mistakenFor'])}</code></p>
<p>{escape(item['summary'])}</p>
<a href="{escape(item['source'])}">Source · {case}</a></section>"""
        articles.append((rank, case, setting, '<article>'+desc+''.join(columns)+'</article>'))
    stats = run['results']['held']
    assert [sum(col) for col in zip(*scores)] == [stats[k] for k in ['inter','exact','wins','losses']] == [270,269,3,4]
    assert [s[:2] for s in scores] == [list(x) for x in zip(stats['interPerModel'],stats['perModel'])]
    lines = ''.join(f'<tr><td>{m}</td><td>{a}/142</td><td>{b}/142</td><td>{w}</td><td>{l}</td></tr>'
                    for m,(a,b,w,l) in zip(MODELS,scores))
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Hippocratic Nova · Held-out clinical writing</title><style>{STYLE}</style>
<h1>Hippocratic Nova vs Inter</h1>
<p>On held-out clinical writing, Nova 0.400 had <strong>one fewer exact transcription</strong> than Inter.
Across 28 cases in 142 simulated scenes, each model saw only the boxed text. These results measure machine transcription. Human legibility and clinical benefit remain untested.</p>
<table><thead><tr><th>Model</th><th>Inter</th><th>Nova</th><th>Nova wins</th><th>Nova losses</th></tr></thead>
<tbody>{lines}<tr><th>Combined</th><td>270/284</td><td>269/284</td><td>3</td><td>4</td></tr></tbody></table>
<p>A win means only Nova matched exactly on that model and scene. A loss means only Inter did. The trials reuse cases.
The Inter baseline was known before the design search. Removing two pixels of vertical padding on each side changed the totals to 263 for Inter and 265 for Nova. The ranking is sensitive to the crop.</p>
<p>All scenes are simulations. Source links describe the underlying reports or examples.
The contrast may be hypothetical. An error in a source report does not establish a font defect. Do not use these strings as prescribing instructions.</p>
<p>Losses appear first, then wins, shared misses and exact ties. Each scene includes the model inputs below it.
Each field was resized to fit 248 × 60 on a 256 × 64 canvas. The vertical bar separates independent readings. The glucose meter unit joins its value with a space. Highlighted outputs include all mismatches, even formatting and generation errors.</p>
<p><a href="readings.csv">All readings and sources</a> · <a href="padding.csv">Crop sensitivity</a></p>
<header><b>Target and source</b><b>Inter</b><b>Hippocratic Nova</b></header>
{''.join(a[3] for a in sorted(articles))}</html>"""
    files['index.html'] = html.encode()
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=list(row))
    writer.writeheader()
    for pair in pairs.values():
        writer.writerows(pair.values())
    files['readings.csv'] = output.getvalue().encode()
    path = Path('dist/HippocraticEvidence.zip')
    path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path, 'w') as archive:
        for name, content in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED)
    print(path, path.stat().st_size, scores)


if __name__ == '__main__':
    build()
