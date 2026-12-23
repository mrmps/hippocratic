"""Identifier candidates from the fixed first trial. All dimensions in 2048 units/em."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen

# I advance, bar width, flag on one, zero counter treatment
profiles = {
    'Trial': (1080,680,'stock','dot'),
    'Compact': (920,620,'stock','dot'),
    'Open': (1000,706,'open','dot'),
    'Aligned': (1024,706,'flag','dot'),
    'Flag': (1000,706,'flag','dot'),
    'Wide': (1139,826,'flag','dot'),
    'Cut': (1000,706,'flag','diagonal'),
    'Plain': (1000,706,'flag','plain'),
}


def polygon(points):
    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return pen.glyph()


def design(style, profile):
    f = TTFont(Path('dist/room')/f'id-{style}.woff2',recalcTimestamp=False)
    f.flavor = None
    if profile=='Trial':
        return f
    advance, bar, flag, zero = profiles[profile]
    bold = style=='Bold'
    stem, cap = (288,226) if bold else (200,166)
    if bold:
        bar += 40
    glyphs = f['glyf']
    l,r = (advance-bar)//2,(advance+bar)//2
    a,b = (advance-stem)//2,(advance+stem)//2
    h = 1409
    glyphs['I'] = polygon([(l,0),(l,cap),(a,cap),(a,h-cap),(l,h-cap),(l,h),
                           (r,h),(r,h-cap),(b,h-cap),(b,cap),(r,cap),(r,0)])
    f['hmtx']['I'] = (advance,l)
    if flag!='stock':
        x,y = (482,760) if bold else (520,712)
        t = 218 if bold else 157
        points = [(128,0),(128,t),(x,t)] if flag=='flag' else [(x,0)]
        points += [(x,1150),(231,919),(107,1082),(530,1409),(y,1409)] if bold else [
            (x,1199),(228,956),(126,1088),(541,1409),(y,1409)]
        points += [(y,t),(1030,t),(1030,0)] if flag=='flag' else [(y,0)]
        glyphs['one'] = polygon(points)
        glyphs['one'].recalcBounds(glyphs)
        f['hmtx']['one'] = (1139,glyphs['one'].xMin)
    if zero!='dot':
        pen = TTGlyphPen(None)
        g = glyphs['zero']
        g.numberOfContours -= 1
        g.endPtsOfContours.pop()
        g.coordinates = g.coordinates[:g.endPtsOfContours[-1]+1]
        g.flags = g.flags[:g.endPtsOfContours[-1]+1]
        g.draw(pen,glyphs)
        if zero=='diagonal':
            for i,pt in enumerate([(419,513),(603,958),(720,900),(536,455)]):
                (pen.moveTo if i==0 else pen.lineTo)(pt)
            pen.closePath()
        glyphs['zero'] = pen.glyph()
    return f
