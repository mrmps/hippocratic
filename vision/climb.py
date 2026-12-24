"""Build paired clinical text masters and photograph them under the frozen benchmark."""
import asyncio
from concurrent.futures import ProcessPoolExecutor
import ctypes
from itertools import zip_longest
import hashlib
import json
from pathlib import Path
import random
import sys

import freetype as ft
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
import clinical_capture as cap

OUT=Path('dist/climb')
# Height, horizontal scale, tracking in font units, stem gain, alternate set, extra x-height
DESIGNS={
    'Space':(1,1,38,0,0,0),
    'Open':(1.13,1,28,0,0,.045),
    'Wide':(1.07,1.055,4,8,0,0),
    'Narrow':(1.09,.965,35,8,0,.04),
    'Lake':(1.13,1,28,0,2,.045),
    'Port':(1.13,1,28,0,3,.045),
    'Rise':(1.15,1.02,30,0,2,.035),
    'Line':(1.10,1.015,34,6,1,.05),
    'Field':(1.07,1.05,8,8,3,0),
    'Read':(1.10,1.025,21,0,2,.045),
    'Chart':(1.08,1,34,10,2,.04),
    'View':(1.14,1.035,19,4,1,.01),
    'Page':(1.12,1,41,0,3,.06),
    'Index':(1.08,1,40,4,3,.06),
    'Round':(1.1,1.035,18,0,3,.065),
    'Cove':(1.15,1,24,0,1,.06),
}


# Extra sidebearing around narrow letters, independent of overall tracking.
NARROW={'Stem':52,'StemTwo':92,'StemThree':128,'Spur':78,'Pin':100,'Cap':80,
        'Leaf':64,'Arch':74,'Axis':88,'Book':92,'Note':94,'Print':108}
DESIGNS.update({
    'Stem':(1,1,0,0,2,0),
    'StemTwo':(1,1,0,0,3,0),
    'StemThree':(1,1,0,0,2,0),
    'Spur':(1.045,1,8,0,3,.025),
    'Pin':(1.075,1,14,0,2,.045),
    'Cap':(1.115,1,15,0,3,.045),
    'Leaf':(1.13,1,25,0,3,.045),
    'Arch':(1.11,.99,32,0,2,.065),
    'Axis':(1.045,1.01,20,0,3,.04),
    'Book':(1.07,1,18,4,3,.03),
    'Note':(1.04,1,24,0,2,.03),
    'Print':(1.09,1,10,0,3,.055),
})


# Preserve the original numerals, punctuation and caps. Vary the i, l and their neighbors.
DETAIL={
    'Alder':(72,56,0,20,320),'Birch':(112,60,0,28,440),
    'Cedar':(144,64,0,34,520),'Elm':(168,76,0,42,580),
    'Linden':(132,60,46,30,560),'Pine':(94,64,42,26,500),
    'Spruce':(114,44,64,38,470),'Willow':(158,84,52,46,540),
}
CURVED={
    'Reed':(158,0,46,38,580),'Finch':(172,0,58,42,580),
    'Swift':(138,0,0,42,580),'Kite':(148,0,28,42,580),
    'Swan':(176,0,0,32,580),'Wren':(160,0,0,32,580),
    'Quill':(128,0,58,20,420),'Plume':(168,0,0,42,580),
    'Nib':(94,0,42,26,500),'Script':(132,0,46,30,560),
    'Pen':(144,0,52,24,470),'Point':(128,0,58,20,520),
}
CURVED['Clinical']=CURVED['Kite']
ISOLATED={'Seed':(0,36),'Drop':(48,36),'Dot':(92,42),'Grain':(126,42),
          'Dew':(148,42),'Snow':(174,42),'Pearl':(158,26),'Moon':(196,50)}
DETAIL.update({n:(iw,0,0,dot,580) for n,(iw,dot) in ISOLATED.items()})
DETAIL.update(CURVED)
DESIGNS.update({name:(1,1,0,0,2,0) for name in DETAIL})


# Spacing and x-height mutations for the smaller bold product labels.
LABELS={
    'Bay':(1.02,1,34,0,2,.045),'Shore':(1.025,1,40,0,2,.075),
    'Vale':(1.045,1,42,0,2,.08),'Park':(1.065,1,36,0,2,.065),
    'Ridge':(1.08,.99,42,0,2,.08),'Wood':(1.095,1,38,0,2,.025),
    'Trail':(1.12,.99,45,0,2,.055),'Glade':(1.08,1,40,0,2,0),
    'Oak':(1,1,44,0,2,0),'Palm':(1.04,.99,46,0,2,0),
    'Ash':(1.075,1,34,0,2,.035),'Crown':(1.10,1,40,0,2,.045),
}
DESIGNS.update(LABELS)



ARROWS={
    'Aster':(580,82,1409,270),'Cairn':(480,90,1420,205),'Mast':(555,94,1490,220),
    'Sail':(530,105,1460,270),'Wind':(610,96,1500,245),'Dawn':(575,94,1550,300),
    'Lakeview':(535,78,1510,235),'Gale':(590,76,1470,215),'Wing':(475,105,1390,270),
    'Sedge':(545,88,1370,305),'West':(610,104,1450,310),'Trailhead':(600,90,1380,215),
}
ARROWS['Signals']=ARROWS['Cairn']
DESIGNS.update({name:(1,1,0,0,0,0) for name in ARROWS})


def build(job):
    name,style=job
    sy,sx,space,gain,alt,extra=DESIGNS[name]
    f=TTFont(f'fonts/Hippocratic-{style}.ttf',recalcTimestamp=False)
    bold=style=='Bold'
    if name in ARROWS:
        from forms import arrows
        arrows(f,bold,*ARROWS[name])
    if name=='Clinical' and bold:
        alt=0
    if alt:
        from forms import apply
        keep={n:(f['glyf'][n],f['hmtx'][n]) for n in ('I','one','period')}
        if name in ISOLATED:keep['l']=f['glyf']['l'],f['hmtx']['l']
        apply(f,alt,bold)
        if name in LABELS:
            for n,(g,w) in keep.items():f['glyf'][n],f['hmtx'][n]=g,w
            from forms import arrows
            arrows(f,bold,520)
        if name in DETAIL:
            for n,(g,w) in keep.items():
                f['glyf'][n],f['hmtx'][n]=g,w
            from forms import arrows
            iw,lw,other,dot,reach=DETAIL[name]
            arrows(f,bold,reach)
            if name in CURVED:
                from terminals import terminal
                terminal(f,bold,90,20,440,154)
            g=f['glyf']['i']
            for k in range(4):
                x,y=g.coordinates[k]
                g.coordinates[k]=(x+(dot-15)*(-1 if k<2 else 1),y+(dot-20 if k in (1,2) else 0))
    if name in NARROW:
        from forms import arrows
        arrows(f,bold)
    if bold:gain=round(gain*.42)
    glyf=f['glyf']
    if name=='Clinical' and not bold:
        # Keep the old anchors and advances on accented and non-Latin composites.
        from copy import deepcopy
        for base in ('f','j','r','t'):
            source=base+'.original'
            glyf[source]=deepcopy(glyf[base])
            f['hmtx'][source]=f['hmtx'][base]
            for n in f.getGlyphOrder():
                if glyf[n].isComposite():
                    for component in glyf[n].components:
                        if component.glyphName==base:component.glyphName=source
    # Piecewise mapping keeps lowercase bowls matched across ascenders.
    def vertical(y):
        if y<0:return y
        return round(y*sy + extra*max(0,min(y,1082*(1484-y)/402)))
    cmap=f.getBestCmap()
    names={n for cp,n in cmap.items() if 32<=cp<=0x24f or cp in (0x3bc,0x2191,0x2193,0x2264,0x2265)}
    names.update(['I.source','period.source'])
    for n in f.getGlyphOrder():
        if n not in names:continue
        g=glyf[n]
        w,b=f['hmtx'][n]
        if not w:continue
        pad=space
        if n in ('i','l','I','j','t','r','f'):
            pad+=round(NARROW.get(name,0)*(1 if n in ('i','l','I') else .45))
        if alt and name in DETAIL:
            pad={'i':iw,'l':lw,'r':other,'t':other,'f':other,'j':iw}.get(n,0)
        if sy==sx==1 and not pad and not gain:continue
        adv=round(w*sx+pad)
        if g.isComposite():
            for c in g.components:
                if hasattr(c,'x'):
                    c.x=round(c.x*sx)
                    c.y=vertical(c.y)
            f['hmtx'][n]=(adv,round(b*sx+space/2))
            continue
        if not g.numberOfContours:
            f['hmtx'][n]=(adv,b)
            continue
        g.removeHinting()
        pts=(ft.FT_Vector*len(g.coordinates))(*(ft.FT_Vector(round(x*sx),vertical(y)) for x,y in g.coordinates))
        if gain:
            ends=(ctypes.c_short*g.numberOfContours)(*g.endPtsOfContours)
            tags=(ctypes.c_ubyte*len(g.flags))(*[v&1 for v in g.flags])
            outline=ft.FT_Outline(g.numberOfContours,len(pts),pts,ctypes.cast(tags,ctypes.POINTER(ctypes.c_ubyte)),ends,0)
            assert ft.FT_Outline_EmboldenXY(ctypes.byref(outline),gain,gain)==0
        g.coordinates=GlyphCoordinates([(p.x+round((pad-gain)/2),p.y) for p in pts])
        g.recalcBounds(glyf)
        f['hmtx'][n]=(adv,g.xMin)
    os=f['OS/2']
    os.sxHeight=vertical(1082)+gain
    os.sCapHeight=vertical(1409)+gain
    family='Hippocratic Signals' if name in ARROWS else 'Hippocratic Clinical'
    for k,v in {1:family,3:f'{family} 0.300 {style}',4:family+' '+style,5:'Version 0.300',
                6:family.replace(' ','')+'-'+style,10:'Experimental Latin text cut of Hippocratic, derived from Liberation Sans.'}.items():
        for platform,encoding,language in [(3,1,1033),(1,0,0)]:
            f['name'].setName(v,k,platform,encoding,language)
    f['head'].fontRevision=.300
    f.save(OUT/f'{name}-{style}.ttf')


def held(case):
    group=case['text'].casefold().strip()
    return int(hashlib.sha256(group.encode()).hexdigest(),16)%4==0


def selection(cases,phase):
    rng=random.Random(772)
    rows=[r for r in cap.jobs(cases) if r['font']=='Hippocratic']
    if phase in ('all','fresh','signs','blind','arrows'):return rows
    train={c['id'] for c in cases if not held(c)}
    rows=[r for r in rows if r['id'] in train]
    if phase=='train':return rows
    if phase=='isolate':
        return [r for r in rows if any(c in r['expected'] for c in 'ij↑↓') and r['p'] not in ('bottle','vial')]
    if phase=='curve':
        return [r for r in rows if any(c in r['expected'] for c in 'iljrtf↑↓') and r['p'] not in ('bottle','vial')]
    if phase=='labels':return [r for r in rows if r['p'] in ('vial','bottle')]
    if phase=='detail':
        return [r for r in rows if any(c in r['expected'] for c in 'iljrtf↑↓')]
    if phase!='seed':raise ValueError(phase)
    # Stratify the search sample by setting without consulting any model answers.
    by_place={}
    for r in rows:by_place.setdefault(r['p'],[]).append(r)
    subset=[]
    for p,items in by_place.items():
        rng.shuffle(items)
        n=min(len(items),{'ehr':18,'bottle':16,'mar':16,'fax':9,'paper':9,'chart':9,'vial':7}.get(p,3))
        subset.extend(items[:n])
    return subset


async def capture(phase,names):
    OUT.mkdir(parents=True,exist_ok=True)
    external={'Geist':'geist','Source':'source-sans-3'}
    existing={'Hippocratic','Inter',*external}
    with ProcessPoolExecutor(max_workers=10) as pool:
        list(pool.map(build,[(n,s) for n in names for s in ['Regular','Bold'] if n not in existing]))
    source=cap.SITE
    cap.SITE=OUT
    cap.DEST=OUT/'clinical'
    cap.DEST.mkdir(exist_ok=True)
    css=(source/'faces.css').read_text().replace('url(','url(../room/')
    for name in names:
        if name in external:
            for weight in (400,700):
                css+=f'@font-face{{font-family:{name};font-weight:{weight};src:url(../room/{external[name]}-latin-{weight}-normal.woff2)}}'
        if name in existing:continue
        for style,weight in [('Regular',400),('Bold',700)]:
            css+=f'@font-face{{font-family:{name};font-weight:{weight};src:url({name}-{style}.ttf)}}'
    (OUT/'faces.css').write_text(css)
    cases=[c for c in json.loads((source/'writing.json').read_text())['cases'] if not c.get('synthetic')]
    if phase=='fresh':
        from fresh import fresh_cases
        cases=fresh_cases()
    if phase in ('signs','blind','arrows'):
        from fresh import SIGNS
        labels=SIGNS if phase=='signs' else [mark+num for num in
            ('4','9','12','18','27','38','51','64','73','99','102','138','0.8','2.4','5.1','12.6') for mark in ('↑','↓')]
        source_rows=[c for c in cases if c['id']=='clinical-12']
        cases=[dict(id=f'trend-{j}',text=value,mistakenFor='',field='Change',illustration=46,
                    appearsIn=['chart','mar','paper','fax']) for j,value in enumerate(labels)]
        if phase=='arrows':cases.extend(source_rows)
    cap.FONTS=['Hippocratic']
    rows=selection(cases,phase)
    jobs=[dict(r,font=n) for r in rows for n in names]
    # A fractional translation on the screenshot sheet can change anti-aliasing.
    cap.FONTS=['Base','Hippocratic','Inter','Atkinson']
    slots={(r['id'],r['p']):i%16 for i,r in enumerate(cap.jobs(cases)) if r['font']=='Hippocratic'}
    cap.FONTS=names
    buckets=[[] for _ in range(16)]
    for r in jobs:
        r['slot']=slots[r['id'],r['p']]
        buckets[r['slot']].append(r)
    batches=iter([[r for r in batch if r] for batch in zip_longest(*buckets)])
    if phase=='all':
        # Reproduce the original sheet, including adjacent cells for identical compositing.
        cap.FONTS=['Base','Hippocratic','Inter','Atkinson']
        original=list(cap.jobs(cases))
        batch_list=[]
        for n in names:
            cells=[dict(r,font=n) if r['font']=='Hippocratic' else r for r in original]
            batch_list.extend(cells[i:i+16] for i in range(0,len(cells),16))
        batches=iter(batch_list)
        cap.FONTS+=names
    print(len(rows),'placements',len(names),'faces',flush=True)
    async with cap.async_playwright() as pw:
        browser=await pw.chromium.launch()
        with (cap.DEST/'manifest.jsonl').open('w') as output:
            await asyncio.gather(*(cap.worker(browser,cases,batches,output) for _ in range(8)))
        await browser.close()
    manifest=cap.DEST/'manifest.jsonl'
    if phase=='all':
        lines=[line for line in manifest.read_text().splitlines() if json.loads(line)['font'] in names]
        manifest.write_text('\n'.join(lines)+'\n')
    (OUT/(phase+'-'+names[0]+'.jsonl')).write_bytes(manifest.read_bytes())


if __name__=='__main__':
    asyncio.run(capture(sys.argv[1],sys.argv[2:] or list(DESIGNS)))
