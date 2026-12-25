"""Explore dot height and I bars on synthetic probes only. A lost individual
condition, extra fused neighbors or width change blocks selection. The reviewed
case set is evaluated once after selection. Never install a candidate here.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

from evaluate import faces, fixtures, measure, run

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from build import draw, PROFILES
from ink import render


def rank(task):
    style, bars, dot, out, rows = task
    target = out / f'{style}-{bars}-{dot}.ttf'
    font = draw(style,bars,dot,*PROFILES[style][2:])
    mark = font['glyf']['period']
    ratio = (mark.yMax - mark.yMin) / (mark.xMax - mark.xMin)
    font.save(target)
    ref = ROOT/f'fonts/Hippocratic-{style}.ttf'
    a, b = faces(ref), faces(target)
    gains = losses = widths = 0
    for row in rows:
        x, u, _ = measure(a,row)
        y, v, _ = measure(b,row)
        gains += int((x & ~y).sum())
        losses += int((y & ~x).sum())
        widths += u != v
    before, gaps = render(ref,list(range(10,25)),[0])
    after, new = render(target,list(range(10,25)),[0])
    fused = sum(int((new[k] & ~gaps[k]).sum()) for k in gaps)
    controls = sum(int((after[k] & ~before[k]).sum()) for k in before)
    return dict(style=style,bars=bars,dot=dot,gains=gains,losses=losses,
                widths=widths,fused=fused,controls=controls,aspect=round(ratio,5))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'dist/search')
    parser.add_argument('--probes',type=Path)
    parser.add_argument('--workers',type=int,default=6)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    pairs = [('decimal', f'{n}.{9-n}',f'{n}{9-n}') for n in range(10)]
    pairs.extend(('glyph',f'{c}I{c}',f'{c}l{c}') for c in '0123456789')
    holdout = {(r['a'],r['b']) for r in fixtures()}
    holdout |= {(b,a) for a,b in holdout}
    if args.probes:
        pairs.extend((r['mechanism'],r['a'],r['b']) for r in json.loads(args.probes.read_text())
                     if r.get('status')=='candidate')
    rows = [dict(id=f'train-{i}',mechanism=k,a=a,b=b)
            for i,(k,a,b) in enumerate(sorted(set(pairs))) if (a,b) not in holdout]
    tasks = [(s,x+dx,y+dy,args.out,rows) for s,(x,y,*_) in PROFILES.items()
             for dx in (-12,0,12) for dy in (-45,-30,-15,0,15)]
    with ProcessPoolExecutor(args.workers) as pool:
        scores = list(pool.map(rank,tasks))
    winners = []
    for style,(x,y,*_) in PROFILES.items():
        valid = [s for s in scores if s['style']==style and 0.9 <= s['aspect'] <= 1.13 and
                 not any(s[k] for k in ['losses','widths','fused','controls'])]
        best = min(valid,key=lambda s:(-s['gains'],abs(x-s['bars'])+abs(y-s['dot'])))
        winners.append(best)
        print(best)
        path = args.out/f"{style}-{best['bars']}-{best['dot']}.ttf"
        (args.out/f'Hippocratic-{style}.ttf').write_bytes(path.read_bytes())
    report = run(fixtures(), args.out)
    shipped = run(fixtures(), ROOT/'fonts')
    gained = lost = widths = 0
    for lhs,rhs in zip(shipped['cases'],report['cases'],strict=True):
        for style in PROFILES:
            old, new = lhs['scores'][style],rhs['scores'][style]
            gained += len(set(old['afterAt']) - set(new['afterAt']))
            lost += len(set(new['afterAt']) - set(old['afterAt']))
            widths += new['advanceChanged']
    audit = dict(gained=gained,lost=lost,widthChanges=widths)
    print('Reviewed cases vs shipping build',audit)
    (args.out/'search.json').write_text(json.dumps(dict(training=rows,grid=scores,
        selected=winners,reviewed=audit),indent=2)+'\n')
    if lost or widths:
        raise SystemExit('Rejected on reviewed cases')
