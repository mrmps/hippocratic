"""Bundle the model inputs without re-encoding the clinical WebPs or losing ID pixels."""
import csv
import gzip
import hashlib
import io
import json
import shutil
from pathlib import Path

from PIL import Image, ImageChops
from id_capture import PATCH, SIZE, SITE, OUT

ROOT = OUT.parent
DEST = Path('vision/table')


def bundle():
    DEST.mkdir(parents=True, exist_ok=True)
    predictions = []
    for model in ['08b','2b']:
        predictions.append({(r['key'],r['prompt']):r['read']
                            for r in map(json.loads,(ROOT/(model+'.jsonl')).open())})
    images, rows, indexes, prompts = [], [], {}, []
    backgrounds = {}
    for p in PATCH:
        path = OUT/(p+'.png')
        backgrounds[p] = Image.open(path)
        shutil.copyfile(path, DEST/('bench-'+p+'.png'))
    for folder in ['id','clinical']:
        part, data = 0, bytearray()
        for r in map(json.loads,(ROOT/folder/'manifest.jsonl').open()):
            key, p, prompt = r['key'], r['p'], r['prompt']
            if key not in indexes:
                patch = None
                if folder=='id':
                    x,y = patch = PATCH[p]
                    im = Image.open(OUT/(key+'.png'))
                    tile = im.crop((x,y,x+SIZE[0],y+SIZE[1]))
                    check = backgrounds[p].copy()
                    check.paste(tile,patch)
                    buf = io.BytesIO()
                    tile.save(buf,'PNG')
                    chunk = buf.getvalue()
                else:
                    chunk = (ROOT/folder/(key+'.webp')).read_bytes()
                    check = Image.open(io.BytesIO(chunk)).convert('RGB')
                assert hashlib.sha256(check.tobytes()).hexdigest()==key
                if len(data)>1_500_000:
                    (DEST/name).write_bytes(data)
                    part += 1
                    data.clear()
                name = f'bench-{folder}-{part}.bin'
                if not data:
                    data.extend(b'HIPPO1')
                indexes[key] = len(images)
                images.append([key,name,len(data),len(chunk),patch])
                data.extend(chunk)
            if prompt not in prompts:
                prompts.append(prompt)
            reads = [results[key,prompt] for results in predictions]
            rows.append([r['id'],p,r['font'],r['side'],indexes[key],r['expected'],*reads,prompts.index(prompt)])
        (DEST/name).write_bytes(data)
    print(len(rows),'readings per model,',len(images),'unique images')
    (DEST/'bench.json.gz').write_bytes(gzip.compress(json.dumps(dict(images=images,rows=rows,prompts=prompts),
        separators=(',',':'),ensure_ascii=False).encode(),mtime=0))


def stage():
    raw = gzip.decompress((DEST/'bench.json.gz').read_bytes())
    bench = json.loads(raw)
    if (DEST/'cut.json.gz').exists():
        from zipfile import ZipFile, ZIP_DEFLATED
        extra=json.loads(gzip.decompress((DEST/'cut.json.gz').read_bytes()))
        bench['held']=extra['held']
        for field in ['images','rows']:
            bench[field].extend(extra[field])

        if (DEST/'indicators.json.gz').exists():
            (SITE/'indicators.json').write_bytes(gzip.decompress((DEST/'indicators.json.gz').read_bytes()))
            shutil.copyfile(DEST/'indicators.bin',SITE/'indicators.bin')
            shutil.copyfile('scenes/signals.html',SITE/'signals.html')
            for slug in ['geist','source-sans-3']:
                package=Path('compare/node_modules/@fontsource')/slug
                shutil.copyfile(package/'LICENSE',SITE/(slug+'-LICENSE.txt'))
                for weight in (400,700):
                    shutil.copy(package/'files'/f'{slug}-latin-{weight}-normal.woff2',SITE)
        for family in ['Clinical','Signals']:
            folder=Path('fonts')/family.lower()
            if not folder.exists():continue
            with ZipFile(SITE/(family+'.zip'),'w',ZIP_DEFLATED) as archive:
                for path in sorted(folder.iterdir()):
                    if path.suffix in ('.ttf','.woff2','.css','.txt'):
                        archive.write(path,path.name)
                        if path.suffix=='.woff2':shutil.copyfile(path,SITE/path.name)
                    if path.suffix=='.csv':shutil.copyfile(path,SITE/(family.lower()+'-'+path.name))
    for name in {im[1] for im in bench['images']} | {'bench-'+p+'.png' for p in PATCH}:
        shutil.copyfile(DEST/name,SITE/name)
    boxes=json.loads(gzip.decompress((DEST/'boxes.json.gz').read_bytes()))
    backgrounds={p:Image.open(DEST/f'bench-{p}.png').crop((x,y,x+SIZE[0],y+SIZE[1])) for p,(x,y) in PATCH.items()}
    tiles={}
    for i,p,font,_,index,*_ in bench['rows']:
        image=bench['images'][index]
        if len(image)>5:continue
        _,name,start,length,patch=image
        if patch:
            if name not in tiles:tiles[name]=(DEST/name).read_bytes()
            tile=Image.open(io.BytesIO(tiles[name][start:start+length]))
            l,t,r,b=ImageChops.difference(tile,backgrounds[p]).getbbox()
            image.append([[patch[0]+l,patch[1]+t,r-l,b-t]])
        else:
            image.append(boxes['~'.join((i,p,font))])
    (SITE/'bench.json').write_text(json.dumps(bench,ensure_ascii=False,separators=(',',':')))
    base = {(i,p,s):(expected,a,b) for i,p,font,s,_,expected,a,b,_ in bench['rows'] if font=='Base'}
    with (SITE/'bench.csv').open('w',newline='') as out:
        csvout = csv.writer(out)
        csvout.writerow(['case','setting','font','side','expected','Qwen3.5-0.8B','Qwen3.5-2B',
                         '0.8B vs Base','2B vs Base','rgb_sha256','prompt'])
        for i,p,font,s,index,expected,a,b,prompt in bench['rows']:
            original,*reads = base[i,p,s]
            assert original==expected
            states = [('both correct' if ref==expected else 'win') if read==expected else
                      ('loss' if ref==expected else 'both wrong') for read,ref in zip([a,b],reads)]
            csvout.writerow([i,p,font,s,expected,a,b,*states,bench['images'][index][0],bench['prompts'][prompt]])


if __name__=='__main__':
    import sys
    if '--stage' not in sys.argv:
        bundle()
    stage()
