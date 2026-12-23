"""Build an ID-only experiment. Wider advances deliberately break metric compatibility."""
from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


def build_identifier(site):
    css = []
    for style, weight in [('Regular', 400), ('Bold', 700)]:
        font = TTFont(f'fonts/Hippocratic-{style}.ttf', recalcTimestamp=False)
        # Keep the trial out of ordinary prose, measurements and decimal numbers.
        keep = subset.Subsetter()
        keep.populate(text=' ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-')
        keep.subset(font)
        glyphs = font['glyf']
        width, stem, cap = (680, 204, 164) if weight == 400 else (734, 286, 232)
        center = 540
        l, r = center-width//2, center+width//2
        a, b = center-stem//2, center+stem//2
        h = 1409
        pen = TTGlyphPen(None)
        pen.moveTo((l, 0))
        for pt in [(l,cap),(a,cap),(a,h-cap),(l,h-cap),(l,h),(r,h),
                   (r,h-cap),(b,h-cap),(b,cap),(r,cap),(r,0)]:
            pen.lineTo(pt)
        pen.closePath()
        glyphs['I'] = pen.glyph()
        font['hmtx']['I'] = (center*2, l)
        pen = TTGlyphPen(None)
        glyphs['zero'].draw(pen, glyphs)
        pen.moveTo((569, 574))
        pen.qCurveTo((458, 574), (458, 705))
        pen.qCurveTo((458, 836), (569, 836))
        pen.qCurveTo((680, 836), (680, 705))
        pen.qCurveTo((680, 574), (569, 574))
        pen.closePath()
        glyphs['zero'] = pen.glyph()
        for key, value in {1:'Hippocratic ID Trial', 2:style, 3:f'Hippocratic ID Trial 0.001 {style}',
                           4:f'Hippocratic ID Trial {style}', 5:'Version 0.001',
                           6:f'HippocraticIDTrial-{style}',10:'Experimental wider I and dotted zero.'}.items():
            font['name'].setName(value,key,3,1,1033)
        font['head'].fontRevision = 0.001
        font.flavor = 'woff2'
        path = f'id-{style}.woff2'
        font.save(site/path)
        css.append(f'@font-face{{font-family:IDTrial;font-weight:{weight};src:url({path})}}')
    return css
