"""Run from the repository root. Failures include lost marks, indistinguishable
strings, blank renderings, changed advances, missing glyphs and invalid evidence.
Comparing a number with a shorter string can reward whitespace, so render an
invisible point in exactly the same slot for the decimal visibility test.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

HERE = Path(__file__).resolve().parent
SIZES = (10, 11, 12, 14, 16, 20, 24)
BLURS = (0, .55, .9)
CUTS = (96, 144, 192)


def fixtures():
    cases = json.loads((HERE / 'curated.json').read_text())
    for i, row in enumerate(json.loads(Path('tests/cases.json').read_text())):
        cases.append(dict(id=f'clinical-{i+1}', title=row['note'], summary=row['note'],
                          source=row['source'], mechanism=row['kind'], a=row['a'], b=row['b'],
                          reconstruction=True, evidence=row['evidence']))
    return cases


def faces(path):
    font = TTFont(path, recalcTimestamp=False)
    cmap = font.getBestCmap()
    font['glyf'][cmap[46]] = TTGlyphPen(None).glyph()
    out = io.BytesIO()
    font.save(out)
    return cmap, [(size, ImageFont.truetype(path, size),
                   ImageFont.truetype(io.BytesIO(out.getvalue()), size)) for size in SIZES]


def measure(family, row, capture=None):
    cmap, styles = family
    a, b = row['a'], row['b']
    if not a.strip() or not b.strip() or a == b or any(ord(c) not in cmap for c in a+b):
        raise ValueError(f"Invalid or unsupported pair {row['id']}")
    point = row['mechanism'] == 'decimal' and a.count('.') == 1 and a.replace('.', '') == b
    losses, advances, margins = [], [], []
    for size, normal, blank in styles:
        advances.extend([normal.getlength(a), normal.getlength(b)])
        height = size*3
        canvas = Image.new('L', (int(max(advances))+size*2, height*2))
        draw = ImageDraw.Draw(canvas)
        draw.text((size, size*2), a, font=normal, fill=255, anchor='ls')
        draw.text((size, size*2+height), a if point else b,
                  font=blank if point else normal, fill=255, anchor='ls')
        for blur in BLURS:
            raster = np.asarray(canvas.filter(ImageFilter.GaussianBlur(blur)))
            if row['mechanism'] in ('clipping', 'truncation'):
                raster = raster[:, size:size + 72]
            left, right = np.split(raster, 2)
            if capture is not None:
                capture(size, raster)
            for cut in CUTS:
                x, y = left >= cut, right >= cut
                delta = int(np.count_nonzero(x ^ y))
                losses.append(not delta or not x.any() or not y.any())
                margins.append(delta)
    return np.array(losses), advances, margins


def run(rows, candidate):
    if len({str(r['id']) for r in rows}) != len(rows):
        raise ValueError('Duplicate case IDs')
    report = dict(sizes=SIZES, blur=BLURS, thresholds=CUTS, freetype=features.version('freetype2'),
                  styles={}, cases=[])
    results = []
    for style in ('Regular','Bold'):
        paths = [Path(f'upstream/LiberationSans-{style}.ttf'), candidate/f'Hippocratic-{style}.ttf']
        report['styles'][style] = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        results.append([*map(faces, paths)])
    cache = {}
    for row in rows:
        key = row['a'], row['b'], row['mechanism']
        if key not in cache:
            scores = {}
            for style, (control, test) in zip(report['styles'], results):
                x, widths, _ = measure(control, row)
                y, new, delta = measure(test, row)
                scores[style] = dict(total=len(x), before=int(x.sum()), after=int(y.sum()),
                                     rescued=int((x & ~y).sum()), regressed=int((y & ~x).sum()),
                                     advanceChanged=widths != new, minPixels=min(delta),
                                     beforeAt=np.flatnonzero(x).tolist(), afterAt=np.flatnonzero(y).tolist())
            cache[key] = scores
        report['cases'].append(dict(**row, scores=cache[key]))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--fonts', type=Path, default=Path('fonts'))
    parser.add_argument('--cases', type=Path)
    parser.add_argument('--out', type=Path, default=HERE/'results.json')
    args = parser.parse_args()
    rows = json.loads(args.cases.read_text()) if args.cases else fixtures()
    if not rows:
        raise SystemExit('No cases')
    report = run(rows, args.fonts)
    scores = [s for r in report['cases'] for s in r['scores'].values()]
    totals = {k:sum(s[k] for s in scores) for k in ('total','before','after','rescued','regressed','advanceChanged')}
    print(len(rows), totals)
    report['totals'] = totals
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    if totals['regressed'] or totals['advanceChanged']:
        raise SystemExit('Review regressions before accepting this candidate')
