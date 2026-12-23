"""Bundle raw predictions, lossless native crops and a browsable paired report."""
import csv
import json
from pathlib import Path

from PIL import Image
from stage import stage

site = Path('dist/room')
source = Path('dist/vision')
records = {}
manifest = {}
for folder, model in [(source, '0.8B'), (Path('dist/vision2'), '2B')]:
    meta = json.loads((folder/'run.json').read_text())
    manifest[model] = meta
    rows = [json.loads(row) for row in (folder/'predictions.jsonl').read_text().splitlines()]
    assert len(rows) == meta['observations'] == 1792
    for r in rows:
        key = (r['kind'], r['text'], r['size'], r['blur'], r['font'])
        common = [*key, r['width'], r['image']]
        record = records.setdefault(key,common.copy())
        assert record[:7]==common and len(record)==(7 if model=='0.8B' else 9)
        record.extend([r['read'], r['minToken']])
assert len(records)==1792 and all(len(row)==11 for row in records.values())
assert manifest['0.8B']['fonts']==manifest['2B']['fonts']
rows = sorted(records.values())
with Path('vision/results.csv').open('w') as out:
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['kind','expected','px','sigma','font','advance','pixels_sha256','read_0.8B','min_token_0.8B','read_2B','min_token_2B'])
    writer.writerows(rows)
Path('vision/models.json').write_text(json.dumps(manifest,indent=2)+'\n')
keys = sorted({row[6] for row in rows})
sheet = Image.new('RGB',(160*32,64*((len(keys)+31)//32)))
for i,key in enumerate(keys):
    with Image.open(source/(key+'.png')) as crop:
        sheet.paste(crop,((i%32)*160,(i//32)*64))
sheet.save('vision/crops.png',optimize=True)
stage(site)
