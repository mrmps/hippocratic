"""Screen curved lowercase l terminals at matched sizes in both weights."""
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import product
from io import BytesIO
from pathlib import Path

from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
import numpy as np
from type_review import centered, mask, raster, SIZES


def terminal(font,bold,length,lift,start,margin):
    stem,t=(280,212) if bold else (180,152)
    x=142 if bold else 132
    b=x+stem
    end=b+length
    p=TTGlyphPen(None)
    p.moveTo((x,start))
    p.lineTo((x,1484))
    p.lineTo((b,1484))
    p.lineTo((b,start))
    p.qCurveTo((b,t),(b+length//2,t))
    p.qCurveTo((end-32,t),(end-12,t+lift))
    p.lineTo((end, lift))
    p.qCurveTo((end-35,0),(b+length//2,0))
    p.qCurveTo((x,0),(x,start))
    p.closePath()
    font['glyf']['l']=p.glyph()
    font['hmtx']['l']=(end+margin,x)


def inspect(binary):
    distances=[]
    for size in SIZES:
        face=raster(binary,size)
        a=centered(mask(face,'l'))
        for letter in '1Ii':
            b=centered(mask(face,letter))
            distances.append(float(np.abs(a-b).sum()/(a.sum()+b.sum())))
    return np.array(distances)


def prepare():
    global faces
    faces=[]
    for style in ['Regular','Bold']:
        f=TTFont(f'fonts/Hippocratic-{style}.ttf')
        keep=subset.Subsetter()
        keep.populate(text='1Ili')
        keep.subset(f)
        buf=BytesIO()
        f.save(buf)
        faces.append((f,inspect(buf.getvalue())))


def rate(args):
    ratios=[]
    for bold,(f,base) in enumerate(faces):
        terminal(f,bold,*args)
        buf=BytesIO()
        f.save(buf)
        ratios.extend(inspect(buf.getvalue())/base)
    return [round(min(ratios),5),round(float(np.mean(ratios)),5),*args]


if __name__=='__main__':
    shapes=product(range(90,216,15),[0,20,40,60],[320,360,400,440],[94,124,154])
    with ProcessPoolExecutor(max_workers=10,initializer=prepare) as pool:
        results=sorted(pool.map(rate,shapes,chunksize=4),reverse=True)
    with Path('dist/climb/terminals.csv').open('w') as out:
        writer=csv.writer(out)
        writer.writerow(['min_ratio','mean_ratio','length','lift','start','right_margin'])
        writer.writerows(results)
    print(results[:4])
