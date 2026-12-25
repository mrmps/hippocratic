from base64 import b64encode
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen

# All accumulator glyphs for a digit share the same outline and advance.
def glyph(name):
    p = TTGlyphPen(None)
    def rect(x, y, w, h):
        p.moveTo((x,y))
        for v in [(x,y+h),(x+w,y+h),(x+w,y)]:
            p.lineTo(v)
        p.closePath()
    if name.startswith('d'):
        segments = ['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg']
        for s in segments[int(name[1])]:
            if s in 'agd':
                rect(105,{'a':630,'g':315,'d':0}[s],330,75)
            else:
                rect(440 if s in 'bc' else 25, 355 if s in 'bf' else 42,75,308)
    elif name == 'left':
        rect(380,-50,65,810)
        for y in (-50,695): rect(445,y,95,65)
    elif name in ('right','warning'):
        rect(95,-50,65,810)
        for y in (-50,695): rect(0,y,95,65)
        if name == 'warning':
            rect(315,245,100,430)
            rect(315,35,100,100)
    return p.glyph()

def compile_font():
    cmap={91:'left',93:'right',**{48+i:f'd{i}' for i in range(10)}}
    glyphs=['.notdef',*cmap.values(),'warning']
    D=range(10)
    glyphs += [f'd{i}s{s}' for i in D for s in D]
    f=FontBuilder(1000,isTTF=True)
    f.setupGlyphOrder(glyphs)
    f.setupCharacterMap(cmap)
    shapes={n:glyph(n) for n in glyphs}
    f.setupGlyf(shapes)
    f.setupHorizontalMetrics({n:(560,getattr(g,'xMin',0)) for n,g in shapes.items()})
    f.setupHorizontalHeader(ascent=860,descent=-140)
    f.setupNameTable({'familyName':'Synthetic Six Lab','styleName':'Regular'})
    f.setupOS2(sTypoAscender=860,sTypoDescender=-140,usWinAscent=860,usWinDescent=140)
    f.setupPost()
    declarations=['@D = ['+' '.join(f'd{i}' for i in D)+'];']
    rules=[]
    for s in D:
        declarations.append(f'@S{s} = ['+' '.join(f'd{i}s{s}' for i in D)+'];')
        for parity in range(2):
            def step(d):
                return (s+(2*d-9*(d>=5) if parity else d))%10
            declarations.append(f'@P{parity}S{s} = ['+' '.join(f'd{i}s{step(i)}' for i in D)+'];')
    declarations.append("@All = ["+" ".join(f"@S{s}" for s in D)+"];")
    rules.append("lookup L0 { sub left @D' @D @D @D @D @D right by @P1S0; } L0;")
    for i in range(1,6):
        rules.append(f'lookup L{i} {{')
        for s in D:
            rules.append(f"sub left {'@All '*(i-1)}@S{s} @D' by @P{1-i%2}S{s};")
        rules.append(f'}} L{i};')
    for s in range(1,10):
        rules.append(f"sub @S{s} right' by warning;")
    fea='\n'.join([*declarations,'feature calt {',*rules,'} calt;'])
    addOpenTypeFeaturesFromString(f.font,fea)
    f.save('SyntheticSix.ttf')

if __name__=='__main__':
    compile_font()
    src=b64encode(Path('SyntheticSix.ttf').read_bytes()).decode()
    Path('Demo.html').write_text(Path('template.html').read_text().replace('FONTDATA',src))
