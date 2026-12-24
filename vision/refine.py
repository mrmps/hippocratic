"""Run .venv/bin/python vision/refine.py after staging the room and both MLX models.

The all-Clinical manifest from vision/climb.py all Clinical Hippocratic supplies
baseline clipping flags. Model outputs are reused only for identical RGB and prompt.
"""
import asyncio
from copy import deepcopy
from zipfile import ZipFile, ZIP_DEFLATED
import csv
import gzip
import hashlib
import io
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import random
import shutil
import sys
import subprocess
from collections import defaultdict
from statistics import mean
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from terminals import terminal
import clinical_capture as cap
from climb import OUT, held

ROOT=Path('dist/refine')
ORIGINAL=Path('fonts/Hippocratic-Regular.ttf')
CLINICAL=Path('fonts/clinical/Clinical-Regular.ttf')
# i advance change, i dot half-width change, l turn length, lift, shoulder, r/f/t spacing, x-height %
VARIANTS={
    'Aspen':(-52,-15,118,28,402,12,0),
    'Beech':(-26,-10,138,36,430,-10,0),
    'Fir':(32,-4,122,18,412,20,0),
    'Rowan':(-40,-8,152,16,395,16,0),
    'Maple':(12,10,116,26,384,0,0),
    'Hazel':(-62,-20,132,32,446,6,2),
    'Larch':(-18,-6,152,40,425,16,3),
    'Woodland':(-40,-8,120,30,440,4,4),
    'Juniper':(0,4,108,16,385,0,3),
    'Pear':(-20,-16,136,34,400,-8,1),
}

def build(name):
    f=TTFont(CLINICAL,recalcTimestamp=False)
    iw,dot,length,lift,start,other,height=VARIANTS[name]
    terminal(f,False,length,lift,start,148)
    glyf=f['glyf']
    for n in 'ijrtf':
        g=glyf[n]
        advance=iw if n in 'ij' else other
        for k,(x,y) in enumerate(g.coordinates):
            if n in 'ij' and k<4:
                change=dot if n=='i' else 26+dot
                x+=change*(-1 if k<2 else 1)
                y+=change if k in (1,2) else 0
            g.coordinates[k]=(x+advance//2,y)
        g.recalcBounds(glyf)
        f['hmtx'][n]=f['hmtx'][n][0]+advance,g.xMin
    if height:
        # Preserve existing anchors and outlines for composites outside this Latin trial.
        for name_part in list(f.getGlyphOrder()):
            g=glyf[name_part]
            if not g.isComposite():continue
            for part in g.components:
                base=part.glyphName
                if len(base)!=1 or not 'a'<=base<='z':continue
                old=base+'.original'
                if old not in glyf:
                    glyf[old]=deepcopy(glyf[base])
                    f['hmtx'][old]=f['hmtx'][base]
                part.glyphName=old
        for n in 'abcdefghijklmnopqrstuvwxyz':
            g=glyf[n]
            g.removeHinting()
            for k,(x,y) in enumerate(g.coordinates):
                g.coordinates[k]=(x,y+round(height*.01*max(0,min(y,1082*(1484-y)/402))))
            g.recalcBounds(glyf)
        f['OS/2'].sxHeight=round(1082*(1+height*.01))
    rename(f,'Regular')
    f.save(ROOT/(name+'.ttf'))

def rename(f,style):
    family='Hippocratic Refined'
    for code,value in {1:family,3:family+' 0.310 '+style,4:family+' '+style,5:'Version 0.310',6:'HippocraticRefined-'+style}.items():
        for platform,encoding,language in [(3,1,1033),(1,0,0)]:
            f['name'].setName(value,code,platform,encoding,language)
    f['head'].fontRevision=.310

def kit_zip(name):
    kit=Path('fonts/refined')
    bold=TTFont('fonts/clinical/Clinical-Bold.ttf',recalcTimestamp=False)
    rename(bold,'Bold')
    with ZipFile(kit/'HippocraticRefined.zip','w',ZIP_DEFLATED) as archive:
        archive.write(kit/'OFL.txt','OFL.txt')
        archive.write(kit/'Refined-Regular.woff2','Refined-Regular.woff2')
        archive.write(ROOT/(name+'.ttf'),'Refined-Regular.ttf')
        for ext in ['ttf','woff2']:
            bold.flavor=None if ext=='ttf' else ext
            stream=io.BytesIO()
            bold.save(stream)
            archive.writestr('Refined-Bold.'+ext,stream.getvalue())
        archive.writestr('refined.css',''.join(
            f'@font-face{{font-family:"Hippocratic Refined";font-weight:{weight};src:url(Refined-{style}.woff2) format("woff2")}}\n'
            for style,weight in [('Regular',400),('Bold',700)]))
        archive.writestr('INSTALL.txt','Hippocratic Refined 0.310. Install both TTFs or serve the WOFF2 files with refined.css. Regular changes Latin lowercase forms. Bold retains Clinical outlines. Retain OFL.txt. Experimental model benchmark only. Human safety and legibility have not been established.\n')

def sheets():
    ROOT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(8) as pool:
        list(pool.map(build,VARIANTS))
    paths={'Hippocratic':ORIGINAL,'Clinical':CLINICAL,**{n:ROOT/(n+'.ttf') for n in VARIANTS}}
    order=list(paths)
    random.Random(472921).shuffle(order)
    (ROOT/'order.json').write_text(json.dumps(order))
    for group in range(3):
        im=Image.new('RGB',(1260,920),'#f3f4f6')
        d=ImageDraw.Draw(im)
        for index in range(4):
            j=4*group+index
            path=str(paths[order[j]])
            y=230*index
            d.rectangle((0,y,1260,y+224),fill='white')
            d.text((20,y+15),chr(65+j),font=ImageFont.truetype(str(ORIGINAL),24),fill='#5f6570')
            for v,size,txt in [(14,13,'Medication history       lisinopril 2.5 mg       08:15      |      Refill requested'),
                              (44,16,'penicillin  |  penicillamine       Brintellix  |  Brilinta       0.125 mg'),
                              (84,20,'Levothyroxine 100 mcg    •    Oral solution'),
                              (130,14,'Patient reports mild dizziness following the initial infusion.'),
                              (159,14,'Follow up in clinic. Check blood pressure, pulse and fluid intake.'),
                              (190,12,'metronidazole   |   metformin       cetirizine   |   stavudine       ID O1I8')]:
                d.text((66,y+v),txt,font=ImageFont.truetype(path,size),fill='#22252a')
            d.text((700,y+6),'Il1i  jft  refill',font=ImageFont.truetype(path,66),fill='#121416')
            d.text((700,y+100),'lisinopril 5 mg',font=ImageFont.truetype(path,44),fill='#121416')
            d.text((700,y+170),'amitriptyline    tiotropium    1.25 mL',font=ImageFont.truetype(path,24),fill='#121416')
        im.save(ROOT/f'blind-{group+1}.png')

def records(path):
    return map(json.loads,path.read_text().splitlines())

def clinical():
    return {(r['id'],r['p']):r for r in records(OUT/'all-Clinical.jsonl') if r['font']=='Clinical'}

def dataset():
    return [c for c in json.loads(Path('dist/room/writing.json').read_text())['cases'] if not c.get('synthetic')]

def frozen():
    data=json.loads(Path('dist/room/bench.json').read_text())
    return {(i,p):(t,a,b,prompt) for i,p,f,_,_,t,a,b,prompt in data['rows'] if f=='Clinical'}

async def capture(names,phase):
    cases=dataset()
    held_ids={c['id'] for c in cases if held(c)}
    base=frozen()
    cap.FONTS=['Base','Hippocratic','Inter','Atkinson']
    original=list(cap.jobs(cases))
    css=Path('dist/room/faces.css').read_text().replace('url(','url(../room/')
    cap.SITE=ROOT
    cap.DEST=ROOT/'clinical'
    cap.DEST.mkdir(exist_ok=True)
    for n in names:
        css+=f'@font-face{{font-family:{n};font-weight:400;src:url({n}.ttf)}}@font-face{{font-family:{n};font-weight:700;src:url(../../fonts/clinical/Clinical-Bold.ttf)}}'
    (ROOT/'faces.css').write_text(css)
    cap.FONTS+=names
    def priority(r):
        if r['id'] in held_ids or any(c in r['expected'] for c in '↑↓'):return 2
        t,a,b,_=base[r['id'],r['p']]
        return int(t==a==b)
    batches=[]
    for i in range(0,len(original),16):
        chunk=original[i:i+16]
        priorities=[priority(r) for r in chunk if r['font']=='Hippocratic']
        eligible=[rank for rank in priorities if (rank<2)==(phase=='train')]
        if not eligible:continue
        for n in names:
            # Keep all neighbors in their original slots for identical subpixel compositing.
            group=[dict(r,font=n) if r['font']=='Hippocratic' else r for r in chunk]
            batches.append((min(eligible),group))
    queue=iter(b for rank,b in sorted(batches,key=lambda x:x[0]))
    full=ROOT/(phase+'.jsonl')
    async with cap.async_playwright() as pw:
        browser=await pw.chromium.launch()
        with full.open('w') as output:
            await asyncio.gather(*(cap.worker(browser,cases,queue,output) for _ in range(8)))
        await browser.close()
    selected=[]
    for r in records(full):
        if r['font'] not in names:continue
        if (phase=='train')!=(priority(r)<2):continue
        selected.append(r)
    full.write_text(''.join(json.dumps(r)+'\n' for r in selected))
    print(phase,len(selected),'placements',flush=True)
    if phase=='train':shutil.copyfile(full,ROOT/'clinical/manifest.jsonl')

def read():
    for path in ('08b.jsonl','2b.jsonl'):
        if (OUT/path).exists() and not (ROOT/path).exists():shutil.copyfile(OUT/path,ROOT/path)
    script='from pathlib import Path;import read_table as r;r.ROOT=Path("dist/refine");r.main()'
    jobs=[subprocess.Popen(['dist/vision-env/bin/python','-c',script,'--climb',model],
          env={**os.environ,'PYTHONPATH':'vision','HF_HUB_OFFLINE':'1'}) for model in ['small','--2b']]
    if any([proc.wait() for proc in jobs]):raise RuntimeError('Model read failed')


def answers():
    return [{(r['key'],r['prompt']):r['read'] for r in records(ROOT/path)} for path in ('08b.jsonl','2b.jsonl')]

def read_pair(r,models):
    return tuple(d[r['key'],r['prompt']] for d in models)

def report(full=False):
    data=json.loads(Path('dist/room/bench.json').read_text())
    base=frozen()
    ref=clinical()
    models=answers()
    labels=json.loads((ROOT/'order.json').read_text())
    scores=json.loads(Path('vision/aesthetic-judge.json').read_text())['scores']
    test=set(data['held'])
    original={(i,p):(a,b) for i,p,f,_,_,_,a,b,_ in data['rows'] if f=='Hippocratic' and (i,p) in base}
    forecasts={'Clinical':{k:(a,b) for k,(_,a,b,_) in base.items()},'Hippocratic':original}
    clips=defaultdict(set)
    for phase in ['train','full'] if full else ['train']:
        for r in records(ROOT/(phase+'.jsonl')):
            k=r['id'],r['p']
            n=r['font']
            pair=read_pair(r,models)
            trial=forecasts.setdefault(n,{})
            assert k not in trial or trial[k]==pair,(n,k)
            trial[k]=pair
            if r.get('clipped') and not ref[k].get('clipped'):clips[n].add(k)
    def summarize(name,split,score):
        cases=defaultdict(list)
        exact=wins=losses=new=0
        for k,(t,a,b,_) in base.items():
            i,p=k
            if '↑' in t or '↓' in t:continue
            if split!='all' and (i in test)!=(split=='held'):continue
            if k not in forecasts[name]:return None
            new+=int(k in clips[name])
            for value,standard in zip(forecasts[name][k],[a,b]):
                cases[i].append(value==t)
                exact+=int(value==t)
                wins+=int(value==t and standard!=t)
                losses+=int(value!=t and standard==t)
        accuracy=100*mean(mean(flags) for flags in cases.values())
        placements=sum(map(len,cases.values()))//2
        reward=accuracy-.5*(10-score)-2*new
        return dict(cases=len(cases),placements=placements,accuracy=round(accuracy,5),exact=exact,
                    wins=wins,losses=losses,newClips=new,reward=round(reward,5))
    candidates=[]
    for n in ('Clinical','Hippocratic',*VARIANTS):
        blind=chr(65+labels.index(n))
        score=scores[blind]
        c=dict(name=n,blind=blind,aesthetic=score)
        for split in ('search','held','all'):
            c[split]=summarize(n,split,score)
        assert c['search']['placements']==437
        candidates.append(c)
    ranked=sorted([c for c in candidates if c['name'] in VARIANTS and c['aesthetic']>=7],
                  key=lambda x:x['search']['reward'],reverse=True)
    winner=ranked[0]['name']
    result=dict(candidates=candidates,winner=winner,parameters=VARIANTS,
                axes=['i/j advance delta','i dot half-width delta','l turn length','l lift','l shoulder','r/f/t advance delta','x-height increase (%)'])
    for c in [*candidates[:2],*ranked]:
        print(c['name'],c['search'],c['held'],flush=True)
    if full:
        archive=Path('artifacts/refine')
        archive.mkdir(exist_ok=True)
        for sheet in ROOT.glob('blind-*.png'):shutil.copyfile(sheet,archive/sheet.name)
        audit=io.StringIO()
        writer=csv.writer(audit,lineterminator='\n')
        writer.writerow(['trial','case','setting','expected','0.8B','2B','rgb_sha256','new_clip'])
        for r in sorted(records(ROOT/'train.jsonl'),key=lambda r:(r['font'],r['id'],r['p'])):
            k=r['id'],r['p']
            n=r['font']
            writer.writerow([n,*k,r['expected'],*forecasts[n][k],r['key'],int(k in clips[n])])
        (archive/'search.csv.gz').write_bytes(gzip.compress(audit.getvalue().encode(),mtime=0))
        assert ranked[0]['all']['placements']==579
        Path('vision/refine-results.json').write_text(json.dumps(result,indent=2)+'\n')
    else:(ROOT/'search.json').write_text(json.dumps(result,indent=2)+'\n')
    return winner


def pack(name):
    base=frozen()
    models=answers()
    kit=Path('fonts/refined')
    kit.mkdir(exist_ok=True)
    public=Path('web/public')
    (public/'scenes').mkdir(parents=True,exist_ok=True)
    shutil.copyfile('fonts/OFL.txt',kit/'OFL.txt')
    f=TTFont(ROOT/(name+'.ttf'),recalcTimestamp=False)
    f.flavor='woff2'
    file=kit/'Refined-Regular.woff2'
    f.save(file)
    check=TTFont(file)
    assert check['name'].getDebugName(6)=='HippocraticRefined-Regular'
    assert check.getBestCmap()==f.getBestCmap()
    shutil.copyfile(file,public/file.name)
    kit_zip(name)
    table=Path('vision/table')
    buf=bytearray(b'HIPPO5')
    rows=[]
    images=[]
    prompts=json.loads(Path('dist/room/bench.json').read_text())['prompts']
    jobs=sorted(records(ROOT/'full.jsonl'),key=lambda r:(r['id'],r['p']))
    assert len({(r['id'],r['p']) for r in jobs})==len(jobs)==583
    for r in jobs:
        i,p,key=r['id'],r['p'],r['key']
        t,_,_,prompt=base[i,p]
        assert r['font']==name and prompts[prompt]==r['prompt'] and r['expected']==t
        raw=(ROOT/'clinical'/(key+'.webp')).read_bytes()
        image=Image.open(io.BytesIO(raw)).convert('RGB')
        assert image.size==(320,160) and hashlib.sha256(image.tobytes()).hexdigest()==key
        boxes=r['boxes']
        assert boxes and all(0<=x<x+w<=320 and 0<=y<y+h<=160 for x,y,w,h in boxes),r
        rows.append([i,p,'Refined','a',len(images),t,*read_pair(r,models),prompt])
        images.append([key,'refined.bin',len(buf),len(raw),None,boxes])
        buf.extend(raw)
        (public/'scenes'/(key+'.webp')).write_bytes(raw)
    raw=json.dumps(dict(rows=rows,images=images,prompts=prompts),separators=(',',':'),ensure_ascii=False).encode()
    (table/'refined.bin').write_bytes(buf)
    (table/'refined.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    (public/'refined.json').write_bytes(raw)

if __name__=='__main__':
    if 'resume' not in sys.argv:
        sheets()
        asyncio.run(capture(list(VARIANTS),'train'))
        read()
    name=report()
    if 'resume' not in sys.argv:
        asyncio.run(capture([name],'validation'))
    with (ROOT/'full.jsonl').open('w') as out:
        for phase in ('train','validation'):
            for r in records(ROOT/(phase+'.jsonl')):
                if r['font']==name: print(json.dumps(r),file=out)
    shutil.copyfile(ROOT/'full.jsonl',ROOT/'clinical/manifest.jsonl')
    read()
    assert report(full=True)==name
    pack(name)
