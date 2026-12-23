"""Use the same greedy transcript protocol as run.py. Discovery and evaluation use disjoint codes."""
import csv
import hashlib
import io
import itertools
import random
import sys
from pathlib import Path

from PIL import Image, ImageFont
from fontTools.ttLib import TTFont
from design import design, profiles
from run import MODEL, REV, PROMPT, render, snapshot_download, load, apply_chat_template, stream_generate


def cases(test):
    contexts = ['27','48','39','65','72','94','38','86','57','41','78','26'] if test else ['28','12','43','58','67','93','84','71']
    for i,(x,y) in enumerate(contexts):
        for a,b in itertools.product('O0','I1'):
            code = [a+x+b+y,x+a+y+b,b+x+a+y,x+b+y+a][i%4]
            if test and i>=8:
                code = 'R'+code+'K'
            yield code
    if test:
        yield from ['X382','B279','9268','8673','1054','T82C','K55X','D37A','5286','9312','B8S5','6217','P307','Q987','47CZ','7052']


def face(name,style,size):
    buf = io.BytesIO()
    if name in profiles:
        f = design(style,name)
    elif name=='Atkinson':
        weight=400 if style=='Regular' else 700
        f=TTFont(f'dist/room/atkinson-hyperlegible-next-latin-{weight}-normal.woff2')
    else:
        folder = 'upstream' if name=='LiberationSans' else 'fonts'
        f=TTFont(f'{folder}/{name}-{style}.ttf')
    f.flavor=None
    f.save(buf)
    return ImageFont.truetype(io.BytesIO(buf.getvalue()),size)


def main():
    test='--test' in sys.argv
    aligned='--aligned' in sys.argv
    labels=['LiberationSans','Hippocratic','Atkinson','Trial',sys.argv[sys.argv.index('--test')+1]] if test else [n for n in profiles if n!='Aligned']
    if aligned:
        assert test
        labels=['Aligned']
    conditions=[('Regular',13,0),('Regular',16,0.6),('Bold',14,0.45)] if test else [('Regular',12,0.55),('Regular',18,0)]
    assert set(cases(True)).isdisjoint(cases(False))
    final='--confirm' in sys.argv
    codes=list(cases(test))
    if final:
        labels=['Hippocratic','Atkinson','Trial','Aligned']
        conditions=[('Regular',18,0.45),('Bold',22,0)]
        codes=[]
        for template in ['A{}7{}52','R9{}6{}4','{}B83{}5','8{}6{}27','72{}45{}',
                         '4{}9{}5B','P{}3{}E7','{}68{}79','6{}54{}8','{}37{}Q2']:
            codes.extend(template.format(x,y) for x,y in itertools.product('0O','1I'))
        codes.extend(['382749','K4936N','K89X43','768354','972654','496738','T268XP','X57A46'])
        assert len(set(codes))==48 and not set(codes).intersection([*cases(True),*cases(False)])
    jobs=list(itertools.product(labels,codes,conditions))
    random.Random(982).shuffle(jobs)
    fonts={(n,s,z):face(n,s,z) for n in labels for s,z,_ in conditions}
    model,processor=load(snapshot_download(MODEL,revision=REV,allow_patterns=["*.json","*.safetensors","*.jinja","*.txt"]))
    prompt=apply_chat_template(processor,model.config,PROMPT,num_images=1,enable_thinking=False)
    cache={}
    suffix='2b' if '--2b' in sys.argv else '08b'
    split='aligned' if aligned else ('evaluation' if test else 'discovery')
    if final:
        split='confirmation'
    with Path(f'vision/{split}-{suffix}.csv').open('w') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['font','text','weight','size','blur','advance','read'])
        for i,(name,text,(style,size,blur)) in enumerate(jobs):
            crop,width=render(text,fonts[name,style,size],blur)
            key=hashlib.sha256(crop.tobytes()).digest()
            if key not in cache:
                image=crop.resize((480,192),Image.Resampling.BICUBIC)
                cache[key]=''.join(t.text for t in stream_generate(model,processor,prompt,image=image,
                    max_tokens=12,temperature=0) if t.finish_reason is None).strip()
            writer.writerow([name,text,style,size,blur,width,cache[key]])
            if i%50==0:
                out.flush()
                print(i,len(jobs),len(cache),flush=True)


if __name__=='__main__':
    main()
