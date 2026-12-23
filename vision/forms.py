"""Alternative reading forms for Hippocratic 0.102, in 2048 units per em."""
from copy import deepcopy

from fontTools.pens.ttGlyphPen import TTGlyphPen


def apply(font, variant: int, bold: bool):
    if variant not in (1, 2, 3) or font['head'].unitsPerEm != 2048:
        raise ValueError('Expected form 1–3 and a 2048 UPM Hippocratic source')
    outlines = font['glyf']
    metrics = font['hmtx']

    def install(name, glyph, advance):
        # Composites can reference points by index. Keep the hinted original for them.
        if name in ('l', 'i', 'c', 'e'):
            source = name + '.original'
            outlines[source] = outlines[name]
            metrics[source] = metrics[name]
            for g in font.getGlyphOrder():
                if outlines[g].isComposite():
                    for part in outlines[g].components:
                        if part.glyphName == name:
                            part.glyphName = source
        glyph.removeHinting()
        glyph.recalcBounds(outlines)
        assert glyph.xMin >= 50 and glyph.xMax <= advance - 50, name
        outlines[name] = glyph
        metrics[name] = advance, glyph.xMin

    def polygon(name, points, advance):
        p = TTGlyphPen(None)
        p.moveTo(points[0])
        for coord in points[1:]:
            p.lineTo(coord)
        p.closePath()
        install(name, p.glyph(), advance)

    # Short, symmetrical crossbars and a modestly wider capital I.
    advance = (688 if bold else 624) + (54 if variant == 3 else 0)
    left = 82
    right = advance - left
    t = 212 if bold else 152
    a = (advance - (286 if bold else 192)) // 2
    b = advance - a
    polygon('I', [(left,0),(left,t),(a,t),(a,1409-t),(left,1409-t),
                  (left,1409),(right,1409),(right,1409-t),(b,1409-t),
                  (b,t),(right,t),(right,0)], advance)

    size = (306, 328, 352)[variant-1] + (38 if bold else 0)
    r = (size//2-4, 76, 108)[variant-1]
    x = (569-size)//2
    y = x+size
    p = TTGlyphPen(None)
    p.moveTo((x,r))
    p.lineTo((x,size-r))
    p.qCurveTo((x,size),(x+r,size))
    p.lineTo((y-r,size))
    p.qCurveTo((y,size),(y,size-r))
    p.lineTo((y,r))
    p.qCurveTo((y,0),(y-r,0))
    p.lineTo((x+r,0))
    p.qCurveTo((x,0),(x,r))
    p.closePath()
    install('period',p.glyph(),569)
    if variant == 1:
        return

    # A curved exit distinguishes l from I without adding an upper serif.
    w = 280 if bold else 180
    a = 117
    b = a+w
    end = b + (188 if variant == 3 else 145)
    h = 436 if bold else 358
    p = TTGlyphPen(None)
    p.moveTo((a,h))
    p.lineTo((a,1484))
    p.lineTo((b,1484))
    p.lineTo((b,h))
    p.qCurveTo((b,t),(end-40,t))
    p.lineTo((end,t))
    p.lineTo((end,0))
    p.lineTo((end-60,0))
    p.qCurveTo((a,0),(a,h))
    p.closePath()
    install('l',p.glyph(),end+74)

    i = deepcopy(outlines['i'])
    for idx in range(4):
        x,y = i.coordinates[idx]
        i.coordinates[idx] = (x+(-15 if idx<2 else 15), y+(38 if y==1484 else -10))
    install('i',i,metrics['i'][0])

    # Retain tabular digit widths. Give 1 a clearer diagonal flag.
    a,b = (468,754) if bold else (499,697)
    polygon('one',[(126,0),(126,t),(a,t),(a,1134 if bold else 1205),
                   (154,908 if bold else 957),(154,1170 if bold else 1158),
                   (a+30,1409),(b,1409),(b,t),(1050,t),(1050,0)],1139)
    if variant == 2:
        return

    # Pull the terminals away from the aperture without scaling the bowls.
    for name, groups in [('c', [((9,10) if bold else (19,20),58),
                                ((20,21) if bold else (6,7),-58)]),
                         ('e', [((16,17) if bold else (6,7),-45)])]:
        glyph = deepcopy(outlines[name])
        for indices, dy in groups:
            for idx in indices:
                x,y = glyph.coordinates[idx]
                glyph.coordinates[idx] = x-31,y+dy
        install(name,glyph,metrics[name][0])


def arrows(font, bold, reach=420, weight=82, height=1409, gap=270):
    """A wider arrowhead and a full-height stem for trend indicators."""
    stem = round(weight*1.37) if bold else weight
    head = round(stem*1.37)
    for name in ('arrowup','arrowdown'):
        pen = TTGlyphPen(None)
        outline = [(-stem,0),(-stem,1080),(-reach,1162-reach),(-reach-head,1162-reach+head),
                   (0,1409+head//2),(reach+head,1162-reach+head),(reach,1162-reach),(stem,1080),(stem,0)]
        if name=='arrowdown':
            outline = [(x,1409-y) for x,y in reversed(outline)]
        for j,(x,y) in enumerate(outline):
            (pen.moveTo if j==0 else pen.lineTo)((x+reach+gap,round(y*height/1409)))
        pen.closePath()
        glyph=pen.glyph()
        glyph.recalcBounds(font['glyf'])
        font['glyf'][name]=glyph
        font['hmtx'][name]=(2*(reach+gap),glyph.xMin)
