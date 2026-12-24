"""Capture platform fonts locally, storing only fixed specimen images and predictions.

Run with and without --extra for each of the first three commands:
.venv/bin/python vision/peers.py
dist/vision-env/bin/python vision/peers.py --read
dist/vision-env/bin/python vision/peers.py --read --2b
.venv/bin/python vision/peers.py --pack
node web/prepare.mjs
"""
import json
import sys
from pathlib import Path

GROUPS = {
    'peers': ['Arial', 'Tahoma', 'Verdana', 'Times', 'Helvetica'],
    'extra': ['Courier', 'Narrow', 'Roboto', 'Georgia'],
}
GROUP = 'extra' if '--extra' in sys.argv else 'peers'
ROOT = Path('dist') / GROUP
FACES = GROUPS[GROUP]
FAMILY = {'Times': 'Times New Roman', 'Courier': 'Courier New', 'Narrow': 'Arial Narrow'}


async def capture():
    import asyncio
    import clinical_capture as cap

    cap.DEST = ROOT / 'clinical'
    cap.DEST.mkdir(parents=True, exist_ok=True)
    cap.SITE = ROOT
    css = Path('dist/room/faces.css').read_text().replace('url(', 'url(../room/')
    for name in FACES:
        family = FAMILY.get(name, name)
        for weight, suffix in [(400, ''), (700, ' Bold')]:
            if name == 'Roboto':
                for subset in ['latin', 'greek']:
                    path = f'../../compare/node_modules/@fontsource/roboto/files/roboto-{subset}-{weight}-normal.woff2'
                    ranges = 'unicode-range:U+0370-03FF;' if subset == 'greek' else ''
                    css += f'@font-face{{font-family:PeerRoboto;font-weight:{weight};src:url({path});{ranges}}}'
                continue
            css += f'@font-face{{font-family:Peer{name};font-weight:{weight};src:local("{family}{suffix}")}}'
    (ROOT / 'faces.css').write_text(css)
    cases = [c for c in json.loads(Path('dist/room/writing.json').read_text())['cases'] if not c.get('synthetic')]
    cap.FONTS = ['Peer' + f for f in FACES]
    jobs = [r for r in cap.jobs(cases) if r['font'] in cap.FONTS]
    assert len(jobs) == 583 * len(FACES)
    batches = iter([jobs[i:i+16] for i in range(0, len(jobs), 16)])
    async with cap.async_playwright() as pw:
        browser = await pw.chromium.launch()
        with (cap.DEST / 'manifest.jsonl').open('w') as out:
            await asyncio.gather(*(cap.worker(browser, cases, batches, out) for _ in range(8)))
        await browser.close()


def pack():
    import gzip
    import hashlib
    import io
    from PIL import Image

    out = Path('vision/table')
    base = json.loads(Path('dist/room/bench.json').read_text())
    originals = {(i, p): (t, base['prompts'][q]) for i,p,f,s,_,t,_,_,q in base['rows'] if f == 'Base'}
    rows, images, prompts, seen = [], [], [], {}
    data = bytearray(b'HIPPO1')
    for group, faces in GROUPS.items():
        work = Path('dist') / group
        answers = [{(r['key'], r['prompt']): r['read'] for r in map(json.loads, (work / f'{m}.jsonl').read_text().splitlines())}
                   for m in ('08b', '2b')]
        manifest = list(map(json.loads, (work / 'clinical/manifest.jsonl').read_text().splitlines()))
        assert len(manifest) == len(set((r['id'], r['p'], r['font']) for r in manifest)) == 583 * len(faces)
        for row in sorted(manifest, key=lambda r: (r['id'], r['p'], r['font'])):
            i, place, font = row['id'], row['p'], row['font'].removeprefix('Peer')
            key, prompt, expected = row['key'], row['prompt'], row['expected']
            assert font in faces and originals[i,place] == (expected, prompt)
            boxes = row['boxes']
            assert boxes and all(0 <= x < x+w <= 320 and 0 <= y < y+h <= 160 for x,y,w,h in boxes)
            if key not in seen:
                chunk = (work / 'clinical' / (key + '.webp')).read_bytes()
                rgb = Image.open(io.BytesIO(chunk)).convert('RGB')
                assert rgb.size == (320, 160) and hashlib.sha256(rgb.tobytes()).hexdigest() == key
                seen[key] = len(data), len(chunk)
                data.extend(chunk)
            if prompt not in prompts:
                prompts.append(prompt)
            rows.append([i, place, font, 'a', len(images), expected, *[a[key,prompt] for a in answers], prompts.index(prompt)])
            images.append([key, 'peers.bin', *seen[key], None, boxes])
    raw = json.dumps(dict(rows=rows, images=images, prompts=prompts), ensure_ascii=False, separators=(',', ':')).encode()
    (out / 'peers.bin').write_bytes(data)
    (out / 'peers.json.gz').write_bytes(gzip.compress(raw, mtime=0))
    print(len(rows), 'renders,', len(seen), 'unique inputs')


if __name__ == '__main__':
    if '--pack' in sys.argv:
        pack()
    elif '--read' in sys.argv:
        import read_table
        read_table.ROOT = ROOT
        (ROOT / 'id').mkdir(exist_ok=True)
        (ROOT / 'id/manifest.jsonl').touch()
        read_table.main()
    else:
        import asyncio
        asyncio.run(capture())
