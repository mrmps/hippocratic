"""Serve the recorded benchmark without installing the model runtime."""
import csv
import json
import shutil
from pathlib import Path


def stage(site):
    with Path('vision/results.csv').open() as stream:
        reader = csv.reader(stream)
        next(reader)
        rows = list(reader)
    positions = {key:i for i,key in enumerate(sorted({r[6] for r in rows}))}
    for row in rows:
        row[6] = positions[row[6]]
        row[2] = int(row[2])
        for i in [3,5,8,10]:
            row[i] = float(row[i])
    (site/'observations.json').write_text(json.dumps(rows,separators=(',',':')))
    for name in ['models.json','results.csv','crops.png','vision.html','vision.js']:
        shutil.copyfile(Path('vision')/name,site/name)


if __name__ == '__main__':
    stage(Path('dist/room'))
