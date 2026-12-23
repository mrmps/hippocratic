"""Render two independent label images per ID pair. No ground truth in the model prompt."""
from pathlib import Path
import hashlib
import io
import json
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from fontTools.ttLib import TTFont

SITE = Path('dist/room')
OUT = Path('dist/benchmark/id')
FACES = {'Base':'regular','Hippocratic':'Hippocratic-Regular','IDTrial':'id-Regular',
         'Candidate':'HippocraticID-Regular','Inter':'inter-latin-400-normal',
         'Atkinson':'atkinson-hyperlegible-next-latin-400-normal'}
# Only these rectangles vary within a setting. The browser restores the exact bytes.
PATCH = {'film':(28,54),'inventory':(50,58),'pacs':(15,54)}
SIZE = (168,38)
PROMPT = 'Read the large identifier code in this image. Output only the code, preserving all characters and hyphens. No heading or explanation.'


def backdrop(p):
    rng=random.Random(812)
    small=ImageFont.truetype('upstream/LiberationSans-Regular.ttf',11)
    bold=ImageFont.truetype('upstream/LiberationSans-Bold.ttf',12)
    im=Image.new('RGB',(320,160),'#172430')
    d=ImageDraw.Draw(im)
    if p=='pacs':
        d.rectangle((0,0,320,159),'#060d11')
        d.ellipse((186,18,366,198),'#a7a9a7','#e4e8ec',3)
        d.ellipse((191,23,361,193),'#777a7c','#1e2426',3)
        for i in range(9):
            t=i*math.pi*2/9
            x,y=276+62*math.cos(t),108+62*math.sin(t)
            v=25+i*22
            d.ellipse((x-10,y-10,x+10,y+10),(v,v,v),'#bbb')
        d.ellipse((256,88,296,128),'#42464a','#ecebe9',2)
        d.line((260,108,292,108),'#fa6')
        d.line((276,92,276,124),'#fa6')
        d.rectangle((0,0,319,22),'#263440')
        d.text((15,5),'CT    /    AXIAL REVIEW',font=bold,fill='#e6edef')
        d.text((15,36),'STUDY ID',font=small,fill='#dedfc6')
        d.text((15,98),'TRAINING   ·   PHANTOM',font=small,fill='#95a4b0')
        d.line((15,138,95,138),'#bbc9ca')
        for x in range(15,96,10):d.line((x,134,x,138),'#bbc9ca')
    elif p=='film':
        for j in range(4):
            x=208+j*35
            y=25+abs(j-1)*15
            for k in range(2):
                yy=y+78*k
                d.rounded_rectangle((x-11,yy,x+11,yy+70),10,'#586b7e','#bfced9',3)
                for dy in [0,51]:d.ellipse((x-14,yy+dy,x+14,yy+dy+19),'#8c9aa7','#d7e1e7',2)
                d.ellipse((x-6,yy+7,x+6,yy+64),'#405567')
        im=im.filter(ImageFilter.GaussianBlur(2.5))
        d=ImageDraw.Draw(im)
        d.rectangle((13,17,198,117),'#d8dfe1')
        d.text((28,27),'RADIOLOGY      /      AP',font=bold,fill='#263946')
        d.text((28,93),'STUDY     ·     DEMO',font=small,fill='#465869')
        d.text((265,4),'R',font=bold,fill='#fff')
    else:
        d.rectangle((0,0,319,159),'#68838b')
        d.rounded_rectangle((13,11,315,167),6,'#395760')
        d.rounded_rectangle((9,7,311,166),6,'#c2cbca','#e8ecec',3)
        d.rounded_rectangle((26,18,294,148),4,'#faf8f0','#acb4b3')
        d.rectangle((27,22,293,46),'#23596c')
        d.text((42,27),'DEVICE TRACKING',font=bold,fill='#fff')
        d.text((237,27),'DEMO',font=small,fill='#fff')
        d.rectangle((32,71,47,85),outline='#254049')
        d.text((35,72),'L',font=small,fill='#254049')
        d.text((224,72),'LOT',font=bold,fill='#25383f')
        x=42
        while x<277:
            w=rng.choice([1,2,3,4])
            d.rectangle((x,104,x+w-1,130),'#273131')
            x+=w+rng.choice([1,2,4])
    return im


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    faces={}
    for name,stem in FACES.items():
        f=TTFont(SITE/(stem+'.woff2'))
        f.flavor=None
        data=io.BytesIO()
        f.save(data)
        faces[name]=ImageFont.truetype(io.BytesIO(data.getvalue()),24)
    backgrounds={p:backdrop(p) for p in PATCH}
    for p,im in backgrounds.items():
        im.save(OUT/(p+'.png'))
    cache={}
    with (OUT/'manifest.jsonl').open('w') as output:
        for c in json.loads((SITE/'writing.json').read_text())['cases']:
            if not c.get('synthetic'):continue
            for p in c['appearsIn']:
                x,y=PATCH[p]
                for font,face in faces.items():
                    for side,expected in [('a',c['text']),('b',c['mistakenFor'])]:
                        token=(font,p,expected)
                        if token not in cache:
                            im=backgrounds[p].copy()
                            d=ImageDraw.Draw(im)
                            box=d.textbbox((x,y+28),expected,font=face,anchor='ls')
                            assert x<=box[0] and box[2]<=x+SIZE[0] and box[1]>=y and box[3]<=y+SIZE[1],box
                            d.text((x,y+28),expected,font=face,anchor='ls',fill='#ffe49a' if p=='pacs' else '#152736')
                            key=hashlib.sha256(im.tobytes()).hexdigest()
                            if not (OUT/(key+'.png')).exists():im.save(OUT/(key+'.png'),compress_level=1)
                            cache[token]=key
                        print(json.dumps(dict(id=c['id'],p=p,font=font,side=side,key=cache[token],
                            expected=expected,prompt=PROMPT)),file=output)
    print(len(set(cache.values())),'unique images')


if __name__=='__main__':
    main()
