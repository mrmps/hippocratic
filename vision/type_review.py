"""Compare trial faces against the installed Hippocratic family at clinical text sizes.

Run from the repository root with candidate stems, e.g. python vision/type_review.py Trial.
Measurements diagnose rendering changes, not recognition rates or human preference.
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path('dist/climb')
OUTPUT = ROOT/'review'
SIZES = (12, 14, 16, 20)
CONTRASTS = [('I','l'), ('I','1'), ('1','l'), ('O','0'), ('B','8'), ('S','5'),
             ('2','Z'), ('6','8'), ('c','e'), ('rn','m'), ('.',','), ('μ','u')]
PROBES = [
    'Medication history     08:30     metoprolol succinate',
    'EPINEPHRINE     NOREPINEPHRINE     1.0 mg/mL',
    'lisinopril  2.5 mg     lisinopril  12.5 mg',
    'Hydralazine   ·   Hydroxyzine   ·   0.15 mL',
    'I l 1    O 0    8 B    rn m    c e    μg mg',
    '0.1   1.0   10.0   ↑80   ↓91',
]


def load(path):
    font = TTFont(path)
    font.flavor = None
    buf = io.BytesIO()
    font.save(buf)
    binary = buf.getvalue()
    return font, binary, hb.Font(hb.Face(binary))


def raster(binary, size):
    return ImageFont.truetype(io.BytesIO(binary), size, layout_engine=ImageFont.Layout.BASIC)


def advances(face, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf)
    return [pos.x_advance / face.face.upem for pos in buf.glyph_positions]


def mask(font, text):
    tile = Image.new('L', (72, 48))
    ImageDraw.Draw(tile).text((16, 32), text, font=font, fill=255, anchor='ls')
    return tile


def centered(tile):
    # Double the sampling grid to align even and odd ink widths by half a pixel.
    tile = tile.resize((2*tile.width,2*tile.height), Image.Resampling.NEAREST)
    left, _, right, _ = tile.getbbox()
    result = Image.new('L', tile.size)
    result.paste(tile, ((tile.width-left-right)//2, 0))
    return np.asarray(result.filter(ImageFilter.GaussianBlur(1.1)), dtype=float)


def metrics(face, words):
    tt, binary, hbfont = face
    chars = set(''.join(words)).union(''.join(a+b for a,b in CONTRASTS))
    chars.discard(' ')
    cmap = tt.getBestCmap()
    missing = sorted(c for c in chars if ord(c) not in cmap)
    if missing:
        raise ValueError(f'Missing glyphs {missing}')
    glyphs = {c: tt['glyf'][cmap[ord(c)]] for c in chars}
    outside = sorted(c for c,g in glyphs.items() if g.yMax > tt['hhea'].ascent or g.yMin < tt['hhea'].descent)
    widths = np.array([sum(advances(hbfont, word)) for word in words])
    pairs = {a+b for word in words for a,b in zip(word,word[1:]) if ' ' not in (a,b)}
    steps = {pair:advances(hbfont,pair) for pair in pairs}
    touches, distances, ink = set(), {}, {}
    for px in SIZES:
        font = raster(binary, px)
        tiles = {c:mask(font,c) for c in chars | {'rn'}}
        for c,tile in tiles.items():
            ink[f'{px}/{c}'] = float(np.sum(np.asarray(tile))/255.)
        for a,b in CONTRASTS:
            x,y = centered(tiles[a]), centered(tiles[b])
            distances[f'{px}/{a}:{b}'] = float(np.abs(x-y).sum()/(x.sum()+y.sum()))
        edges = {}
        for c in chars:
            pixels = np.asarray(tiles[c]) >= 128
            edges[c] = (np.where(pixels.any(axis=1),pixels.argmax(axis=1),100),
                        np.where(pixels.any(axis=1),71-pixels[:,::-1].argmax(axis=1),-100))
        for pair, step in steps.items():
            if len(step)==2 and np.min(edges[pair[1]][0]+round(step[0]*px)-edges[pair[0]][1])<=1:
                touches.add(f'{px}/{pair}')
    return widths, touches, distances, ink, outside


def compare(old, new, words):
    widths, touches, distances, ink, outside = new
    ratio = widths/old[0]
    def changes(current, baseline, limit):
        return {k:[round(baseline[k],3),round(v,3)] for k,v in sorted(current.items())
                if v < baseline[k]*limit}
    return {
        'total_width_ratio': round(float(widths.sum()/old[0].sum()),4),
        'p95_width_ratio': round(float(np.percentile(ratio,95)),4),
        'largest_growth': [words[ratio.argmax()],round(float(ratio.max()),4)],
        'outside_line_metrics': outside,
        'touches_before_after': [len(old[1]), len(touches)],
        'new_touches': sorted(touches-old[1]),
        'resolved_touches': sorted(old[1]-touches),
        'blurred_mask_distances_down_over_20pct': changes(distances,old[2],.8),
        'ink_pixels_down_over_15pct': changes(ink,old[3],.85),
        'ink_ratio': round(sum(ink.values())/sum(old[3].values()),4),
        'period_ink_before_after': {k:[round(old[3][k],2),round(v,2)] for k,v in ink.items() if k.endswith('/.')}
    }


def specimen(name, original, candidate):
    sheet = Image.new('RGB',(1080,904),'#f6f7f5')
    draw = ImageDraw.Draw(sheet)
    label = raster(original['Regular'][1],13)
    title = raster(original['Bold'][1],20)
    for col, (heading, family) in enumerate([('Hippocratic 0.102',original),(name,candidate)]):
        x = 20+540*col
        draw.text((x,18),heading,font=title,fill='#163b35')
        y = 62
        for style in ('Regular','Bold'):
            for i,px in enumerate((*SIZES,24,30)):
                dark = i==5
                draw.rectangle((x,y,x+500,y+61),fill='#102734' if dark else 'white')
                draw.text((x+12,y+5),f'{style}   {px} px',font=label,fill='#97bbcd' if dark else '#506560')
                draw.text((x+12,y+52),PROBES[i],font=raster(family[style][1],px),
                          fill='#e5f4fd' if dark else '#102734',anchor='ls')
                y += 68
            y += 8
    sheet.save(OUTPUT/f'{name}.png')


def main(names):
    OUTPUT.mkdir(parents=True,exist_ok=True)
    cases = json.loads(Path('dist/room/writing.json').read_text())['cases']
    words = sorted({c[k] for c in cases if not c.get('synthetic') for k in ('text','mistakenFor')})
    original = {s:load(f'fonts/Hippocratic-{s}.woff2') for s in ('Regular','Bold')}
    base = {s:metrics(face,words) for s,face in original.items()}
    for name in names:
        candidate = {s:load(ROOT/f'{name}-{s}.ttf') for s in original}
        report = {s:compare(base[s],metrics(face,words),words) for s,face in candidate.items()}
        report['text_count'] = len(words)
        report['sizes_px'] = SIZES
        report['method'] = ('HarfBuzz width ratios. Touches count adjacent glyphs with no blank pixel '
                            'on a shared scanline at 50% coverage, rounding pair advance to a pixel. '
                            'Distances use normalized absolute differences of horizontally centered '
                            'masks after 0.55 px Gaussian blur. Thresholds flag cases for visual review.')
        (OUTPUT/f'{name}.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        specimen(name,original,candidate)
        print(name,[(s,report[s]['total_width_ratio'],report[s]['touches_before_after']) for s in original])


if __name__=='__main__':
    main(sys.argv[1:])
