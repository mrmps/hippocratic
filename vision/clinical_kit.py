"""Freeze a single clinical challenger alongside the unchanged comparison inputs."""
import csv
import gzip
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

from PIL import Image
from fontTools.ttLib import TTFont

from climb import OUT, DESIGNS, held
from pack_table import DEST, SITE, stage

KIT=Path('fonts/clinical')


def freeze(name):
    KIT.mkdir(exist_ok=True)
    css=''
    for style,weight in [('Regular',400),('Bold',700)]:
        stem=f'Clinical-{style}'
        shutil.copyfile(OUT/f'{name}-{style}.ttf',KIT/(stem+'.ttf'))
        f=TTFont(KIT/(stem+'.ttf'),recalcTimestamp=False)
        f.flavor='woff2'
        f.save(KIT/(stem+'.woff2'))
        css+=f'@font-face{{font-family:"Hippocratic Clinical";font-weight:{weight};src:url({stem}.woff2) format("woff2")}}\n'
    shutil.copyfile('fonts/OFL.txt',KIT/'OFL.txt')
    (KIT/'clinical.css').write_text(css)
    (KIT/'INSTALL.txt').write_text(
        'Hippocratic Clinical 0.300\n\nExperimental Latin clinical text. Install both TTFs or serve the WOFF2 files with clinical.css.\n'
        'Use the family name Hippocratic Clinical. Layout widths can change. Check truncation before use.\n'
        'For evaluation only. Machine transcription is not evidence of human legibility or clinical safety.\n'
        'Derived from Liberation Sans. Retain OFL.txt when redistributing.\n')
    original=json.loads(gzip.decompress((DEST/'bench.json.gz').read_bytes()))
    prompts=original['prompts']
    lookup={(i,p): (t,prompt) for i,p,font,_,_,t,_,_,prompt in original['rows'] if font=='Hippocratic'}
    data=json.loads((SITE/'writing.json').read_text())['cases']
    test={c['id'] for c in data if not c.get('synthetic') and held(c)}
    reads=[{(r['key'],r['prompt']):r['read'] for r in map(json.loads,(OUT/m).open())} for m in ['08b.jsonl','2b.jsonl']]
    indexes={im[0]:i for i,im in enumerate(original['images'])}
    images,rows=[],[]
    buf=bytearray(b'HIPPO2')
    part=0
    with (KIT/'results.csv').open('w',newline='') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['case','setting','split','expected','0.8B','2B','rgb_sha256'])
        jobs=sorted((r for r in map(json.loads,(OUT/f'all-{name}.jsonl').open()) if r['font']==name),
                    key=lambda r:(r['id'],r['p']))
        assert len(jobs)==len({(r['id'],r['p']) for r in jobs})==583
        for r in jobs:
            i,p,key=r['id'],r['p'],r['key']
            expected,prompt=lookup[i,p]
            assert (expected,prompts[prompt])==(r['expected'],r['prompt'])
            small,large=[d[key,r['prompt']] for d in reads]
            if key not in indexes:
                chunk=(OUT/'clinical'/(key+'.webp')).read_bytes()
                assert hashlib.sha256(Image.open(io.BytesIO(chunk)).convert('RGB').tobytes()).hexdigest()==key
                if len(buf)>1_500_000:
                    (DEST/file).write_bytes(buf)
                    part+=1
                    buf=bytearray(b'HIPPO2')
                file=f'bench-cut-{part}.bin'
                indexes[key]=len(original['images'])+len(images)
                images.append([key,file,len(buf),len(chunk),None])
                buf.extend(chunk)
            rows.append([i,p,'Clinical','a',indexes[key],expected,small,large,prompt])
            writer.writerow([i,p,'held' if i in test else 'search',expected,small,large,key])
    if images:(DEST/file).write_bytes(buf)
    (DEST/'cut.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        design=name,held=sorted(test),images=images,rows=rows,settings=DESIGNS[name])).encode(),mtime=0))
    stage()


if __name__=='__main__':
    freeze(sys.argv[1])
