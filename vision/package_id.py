"""Stage a separate, opt-in identifier face without replacing Hippocratic."""
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED

from design import design

WINNER = 'Aligned'
SITE = Path('dist/room')
FAMILY = 'Hippocratic ID'


def build():
    kit = Path('fonts/id')
    kit.mkdir(exist_ok=True)
    files = []
    css = []
    for style,weight in [('Regular',400),('Bold',700)]:
        f = design(style,WINNER)
        names = f['name']
        for key, value in {
            1:FAMILY, 2:style, 3:f'{FAMILY} 0.200 {style}', 4:f'{FAMILY} {style}',
            5:'Version 0.200', 6:f'HippocraticID-{style}', 8:'Hippocratic contributors',
            10:'Experimental identifier face based on Liberation Sans 2.1.5. Uppercase codes only.',
        }.items():
            names.removeNames(nameID=key)
            names.setName(value,key,3,1,1033)
            names.setName(value,key,1,0,0)
        f['head'].fontRevision = 0.2
        base = f'HippocraticID-{style}'
        for fmt in ['ttf','woff2']:
            path = kit/f'{base}.{fmt}'
            f.flavor = None if fmt=='ttf' else fmt
            f.save(path)
            files.append(path)
            if fmt=='woff2':
                copyfile(path,SITE/path.name)
        css.append(f"""@font-face {{
  font-family: "{FAMILY}";
  src: url("./{base}.woff2") format("woff2");
  font-weight: {weight};
  font-display: swap;
}}""")
    css.append('''.hippocratic-id {
  font-family: "Hippocratic ID", "Liberation Sans", Arial, sans-serif;
  font-variant-numeric: tabular-nums;
  font-synthesis: none;
  letter-spacing: normal;
}''')
    (kit/'id.css').write_text('\n'.join(css)+'\n')
    copyfile('fonts/OFL.txt',kit/'OFL.txt')
    files.extend([kit/'id.css',kit/'OFL.txt',kit/'INSTALL.txt'])
    with ZipFile(SITE/'HippocraticID.zip','w',ZIP_DEFLATED) as package:
        for path in files:
            package.write(path,path.name)


if __name__=='__main__':
    build()
