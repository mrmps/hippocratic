"""Package the arrow-only cut, frozen source comparisons and new indicator readings."""
import csv
import gzip
import hashlib
import io
import json
import shutil
from collections import Counter
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image

from climb import OUT
from pack_table import DEST, stage

KIT=Path('fonts/signals')


def records(name):
    return map(json.loads,(OUT/(name+'.jsonl')).read_text().splitlines())


def package():
    KIT.mkdir(exist_ok=True)
    css=''
    for style,w in [('Regular',400),('Bold',700)]:
        stem='Signals-'+style
        old=TTFont('fonts/Hippocratic-'+style+'.ttf')
        shutil.copyfile(OUT/(stem+'.ttf'),KIT/(stem+'.ttf'))
        f=TTFont(KIT/(stem+'.ttf'),recalcTimestamp=False)
        changed={n for n in old.getGlyphOrder() if old['hmtx'][n]!=f['hmtx'][n] or
                 old['glyf'][n].compile(old['glyf'])!=f['glyf'][n].compile(f['glyf'])}
        assert changed=={'arrowup','arrowdown'}
        f.flavor='woff2'
        f.save(KIT/(stem+'.woff2'))
        css+=f'@font-face{{font-family:"Hippocratic Signals";font-weight:{w};src:url({stem}.woff2) format("woff2")}}\n'
    (KIT/'signals.css').write_text(css)
    shutil.copyfile('fonts/OFL.txt',KIT/'OFL.txt')
    (KIT/'INSTALL.txt').write_text('Hippocratic Signals 0.300\nInstall both TTFs or serve the WOFF2 files with signals.css.\n'
        'Only U+2191 and U+2193 differ from Hippocratic 0.102. Check line fit around these wider arrows.\n'
        'For evaluation only. The model experiment did not measure human legibility or clinical safety.\n'
        'Derived from Liberation Sans. Retain OFL.txt when redistributing.\n')
    comparison={(r['id'],r['p'],r['font']):r for r in records('arrows-Signals')}
    assert len(comparison)==132*6
    reads=[{(r['key'],r['prompt']):r['read'] for r in records(m)} for m in ['08b','2b']]
    buf=bytearray(b'HIPPO3')
    images,rows=[],[]
    with (KIT/'results.csv').open('w',newline='') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['set','case','setting','expected','font','0.8B','2B','rgb_sha256'])
        for phase in ('blind','all'):
            batch=sorted(records(phase+'-Signals'),key=lambda r:(r['id'],r['p'],r['font']))
            base={(r['id'],r['p']):r for r in batch if r['font']=='Hippocratic'}
            # Preserve the frozen two-font images and readings, including the original sheet.
            batch.extend(r for (i,p,f),r in comparison.items()
                         if (i,p) in base and f not in ('Hippocratic','Signals'))
            scores=Counter()
            for r in batch:
                i,p,k,t=r['id'],r['p'],r['key'],r['expected']
                b=base[i,p]
                pair=[d[k,r['prompt']] for d in reads]
                writer.writerow([phase,i,p,t,r['font'],*pair,k])
                if r['font']=='Signals':
                    for text,d in zip(pair,reads):
                        ref=d[b['key'],b['prompt']]
                        scores['both' if text==ref==t else 'win' if text==t else 'loss' if ref==t else 'miss']+=1
                if t[0] not in '↑↓':
                    assert k==b['key']
                    continue
                chunk=(OUT/'clinical'/(k+'.webp')).read_bytes()
                assert hashlib.sha256(Image.open(io.BytesIO(chunk)).convert('RGB').tobytes()).hexdigest()==k
                boxes=comparison[i,p,r['font']]['boxes']
                assert len(boxes)==1 and all(v>0 for v in boxes[0])
                rows.append([i,p,r['font'],'a',len(images),t,*pair])
                images.append([k,'indicators.bin',len(buf),len(chunk),None,boxes])
                buf.extend(chunk)
            print(phase,scores)
    (DEST/'indicators.bin').write_bytes(buf)
    (DEST/'indicators.json.gz').write_bytes(gzip.compress(json.dumps(dict(rows=rows,images=images)).encode(),mtime=0))
    stage()


if __name__=='__main__':
    package()
