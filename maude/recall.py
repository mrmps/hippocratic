"""Independent high-recall screen. Run python maude/recall.py ROOT --workers 6.
Checkpoints under ROOT/recall contain locators only, never report narratives.
Rerun after more downloads. A match is a review lead, not evidence of causality.
"""
import argparse
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import re

RULES = {
    'point': rb'decimal (?:point|place|was|not|is|hard|too)|leading zero|trailing zero|missed the decimal|misplaced decimal',
    'type': rb'\b(?:fonts?|typeface|typography|tiny print|small print|fine print|lettering|type size|print size|small letters|small numbers)\b',
    'read': rb'(?:mis-?read|mistook|misinterpreted|appeared to (?:read|be)|looked like|mistaken for|read as|confused with|thought it (?:said|read))[^.]{0,48}\d',
    'digit': rb'(?:number|digit|letter|numeral|character|zero)[^.;]{0,48}(?:look[s]? like|closely resemble|mistaken for|mistook|confused with|read as|appears? to be)|(?:confused|misread|mistook|mistaken)[^.]{0,36}(?:letter|digit|decimal|numeral|zero|character)',
    'clip': rb'(?:truncat\w*|cut off|overlap\w*|superimposed)[^.;]{0,50}(?:name|label|text|number|letter|digit|dose)|(?:name|label|text|number|letter|digit|dose)[^.;]{0,50}(?:truncated|cut off|overlapping|superimposed)',
    'spacing': rb'(?:no space between|lack of spacing|too close together|run together|too small to read|hard to distinguish|difficult to distinguish|look.alike names|similar spelling)',
}
PATTERNS = [(key, re.compile(value)) for key, value in RULES.items()]
SEEDS = b'decimal|zero|font|typeface|typography|print|letter|type size|small numbers|misread|mis-read|mistook|misinterpreted|appeared to|looked like|mistaken|read as|confused|thought it|digit|numeral|character|truncat|cut off|overlap|superimposed|space between|spacing|close together|run together|too small|distinguish|alike names|similar spelling'
VERSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def process(source):
    out = source.parent.parent/'recall'/(source.name.removesuffix('.tsv.gz')+'.json')
    meta = [VERSION, source.stat().st_size, source.stat().st_mtime_ns]
    if out.exists():
        old = json.loads(out.read_text())
        if old['stamp'] == meta:
            return old['rows'], len(old['matches'])
    matches = []
    index = 0
    seeds = SEEDS.split(b'|')
    with gzip.open(source) as data:
        for index, line in enumerate(data, 1):
            key, _, raw = line.split(b'\t', 2)
            text = raw.lower()
            if not any(seed in text for seed in seeds):
                continue
            codes = [code for code, regex in PATTERNS if regex.search(text)]
            if codes:
                matches.append([index, key.decode(), codes])
    tmp = out.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(stamp=meta, rows=index, matches=matches)))
    tmp.replace(out)
    return index, len(matches)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    (args.root/'recall').mkdir(exist_ok=True)
    paths = sorted((args.root/'shards').glob('*.tsv.gz'))
    if not paths:
        parser.error('No MAUDE shards')
    with ProcessPoolExecutor(args.workers) as pool:
        rows, hits = zip(*pool.map(process, paths))
    print(json.dumps(dict(shards=len(paths), rows=sum(rows), matching_rows=sum(hits))))
