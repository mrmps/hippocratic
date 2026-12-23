"""Compile private classifier output into deterministic, unreviewed probes.

Run python maude/compile_hits.py /tmp/hippo-data after or during classification.
Reruns reuse completed batch results. Output in ROOT/compiled contains no narratives.
Pass compiled/cases.json to evaluate.py. Only use the candidate subset for exploration.
The other subsets are coverage controls, not evidence of a typography incident.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import time

# Use a bounded vocabulary. Never copy a narrative, identifier or arbitrary token
# from the text into a display string. Only short decimal literals can be extracted.
PROBES = {
    'decimal': [('0.1', '01'), ('4.5', '45'), ('.1', '1')],
    'unit': [('μg', 'mg'), ('IU', 'IV'), ('10Units', '100 units')],
    'glyph': [('I1l', 'IIl'), ('O2', '02'), ('68', '88')],
    'clipping': [('metoprolol tartrate', 'metoprolol succinate')],
    'legibility': [('168', '188'), ('10 UNIT/ML', '1000 UNIT/ML')],
    'name': [('vinBLAStine', 'vinCRIStine'), ('predniSONE', 'prednisoLONE')],
}
VISUAL = re.compile(
    r'\b(?:fonts?|typeface|typograph\w*|small (?:print|letter\w*|text|numbers?)|'
    r'(?:letters?|print|text|digits?|numbers?) (?:was |is |were |are )?(?:too |very )?small|'
    r'(?:hard|difficult) to (?:read|distinguish)|illegib\w*|legibility|mis-?read|'
    r'look[ -]?alike|similar (?:drug )?names?|truncat\w*|decimal point|leading zero)\b', re.I)
NON_TYPE = re.compile(
    r'\b(?:bar ?code|scanner|scratches|scratched|cracked|discolou?red|corrosion|rubbed off|'
    r'(?:display|screen).{0,50}(?:dim|fad|blank|broken|black|flicker|damage)|'
    r'(?:dim|blank|black|broken|damaged) (?:display|screen)|missing segments?|'
    r'handwrit\w*|ink smeared|printer failure|missing label|illegible handwriting)\b', re.I)
POINT = re.compile(r'(?<![\w.])([0-9]{0,2}\.[0-9]{1,2})(?![0-9.])')
DOT = re.compile(r'decimal|leading zero|mis-?read', re.I)


CONTEXT = [
    (r'medium[ /-]large|femoral component', [('MEDIUM/LARGE', 'LARGE')]),
    (r'lot (?:no|number)|stock number|serial number|product code', [('LOT 1I0', 'LOT 110'), ('B08', '808')]),
    (r'insulin|glucose|glucometer', [('108', '188'), ('0.5 U', '0.6 U')]),
    (r'syringe|infusion|pump|flow rate', [('10 mL/h', '100 mL/h'), ('1.6', '1.8')]),
    (r'heparin|unit[s]?/ml', [('100 UNITS/ML', '1000 UNITS/ML')]),
    (r'(?:size|diameter|dimensions?)\b', [('4.0 mm', '4.8 mm')]),
    (r'store[d]? flat|storage', [('2°C', '8°C')]),
    (r'hydralazine|hydroxyzine', [('hydrALAZINE', 'hydrOXYzine')]),
    (r'predniso', [('predniSONE', 'prednisoLONE')]),
    (r'vincristine|vinblastine', [('vinBLAStine', 'vinCRIStine')]),
]


def probes(code, text):
    status = ('likely_false_positive' if NON_TYPE.search(text) else
              'candidate' if VISUAL.search(text) else 'unsupported')
    if code == 'decimal' and status == 'candidate':
        numbers = {m.group() for m in POINT.finditer(text)
                   if DOT.search(text, max(0, m.start()-90), m.end()+90)}
        if numbers:
            return status, [(n, n.replace('.', '')) for n in sorted(numbers)]
    if status == 'candidate' and code in {'legibility', 'glyph', 'clipping', 'name'}:
        matched = {pair for pattern, pairs in CONTEXT if re.search(pattern, text, re.I)
                   for pair in pairs}
        if matched:
            return status, sorted(matched)
    return status, PROBES[code]


def scan(root, folder, paths, recall, screen):
    rules = {'point':'decimal','digit':'glyph','read':'glyph','type':'legibility',
             'clip':'clipping','spacing':'legibility'}
    by_row = defaultdict(list)
    for path in paths:
        with gzip.open(path) as f:
            batch = json.load(f)
        for hit in batch['hits']:
            by_row[hit['row']].append((path.name, hit))
    if recall.is_file():
        for row,key,codes in json.loads(recall.read_text())['matches']:
            covered = {hit['code'] for _,hit in by_row[row]}
            for category in sorted({rules[c] for c in codes} - covered):
                by_row[row].append(('recall', dict(id=key, row=row, offset=0,
                                                   code=category, confidence=None)))
    if screen.exists():
        with gzip.open(screen, 'rt') as f:
            for line in f:
                row,key,margin = line.split('\t')
                if float(margin) >= 0 and int(row) not in by_row:
                    by_row[int(row)].append(('screen', dict(id=key, row=int(row), offset=0,
                        code='legibility', margin=float(margin), confidence=None)))
    if not by_row:
        return
    with gzip.open(root/'shards'/(folder.name+'.tsv.gz'), 'rt', encoding='utf-8') as f:
        for index, line in enumerate(f, 1):
            entries = by_row.pop(index, None)
            if not entries:
                continue
            key, kind, text = line.rstrip('\n').split('\t', 2)
            for name, hit in entries:
                offset = hit['offset']
                if (key != hit['id'] or kind != hit.get('type', kind) or not key.isdecimal()
                        or not 0 <= offset < len(text)):
                    raise ValueError(f'Hit does not match {folder.name} row {index}')
                if name == 'screen' and not VISUAL.search(text):
                    continue
                status, pairs = probes(hit['code'], text if name in ('recall','screen') else text[offset:offset+8000])
                yield dict(hit, batch=name, shard=folder.name, status=status, pairs=pairs)
            if not by_row:
                break
    if by_row:
        raise ValueError(f'Missing source rows in {folder.name}')


def write(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    tmp.replace(path)


def compile_hits(root):
    out = root/'compiled'
    cache = out/'cache'
    cache.mkdir(parents=True, exist_ok=True)
    version = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    groups = defaultdict(set)
    counts, classes, distinct = Counter(), Counter(), set()
    batches = model_hits = 0
    with gzip.open(out/'hits.tmp', 'wt') as ledger:
        for source in sorted((root/'shards').glob('*.tsv.gz')):
            slug = source.name.removesuffix('.tsv.gz')
            folder = root/'results'/slug
            recall = root/'recall'/(slug+'.json')
            screen = root/'screen'/(slug+'.tsv.gz')
            paths = sorted(folder.glob('*.json.gz'))
            if not paths and not recall.exists() and not screen.exists():
                continue
            batches += len(paths)
            stamp = [version, source.stat().st_mtime_ns, screen.stat().st_mtime_ns if screen.exists() else None, recall.stat().st_mtime_ns if recall.exists() else None,
                     [[p.name, p.stat().st_mtime_ns] for p in paths]]
            dest = cache/(folder.name+'.json.gz')
            if dest.exists():
                with gzip.open(dest) as f:
                    data = json.load(f)
            else:
                data = {}
            if data.get('stamp') != stamp:
                data = dict(stamp=stamp, hits=list(scan(root, folder, paths, recall, screen)))
                with gzip.open(dest.with_suffix('.tmp'), 'wt') as f:
                    json.dump(data, f)
                dest.with_suffix('.tmp').replace(dest)
            for h in data['hits']:
                key, status, code = h['id'], h['status'], h['code']
                ledger.write(json.dumps(h)+'\n')
                model_hits += h['batch'] not in ('recall','screen')
                distinct.add(key)
                counts[status] += 1
                classes[code] += 1
                for a, b in h['pairs']:
                    groups[status, code, a, b].add(key)
    rows = []
    for (status, code, a, b), ids in sorted(groups.items()):
        digest = hashlib.sha256(json.dumps([status, code, a, b]).encode()).hexdigest()[:16]
        keys = sorted(ids, key=int)
        rows.append(dict(id='probe-'+digest, title='Unreviewed '+code+' probe',
                         a=a, b=b, mechanism=code, reconstruction=True,
                         summary='Synthetic comparison. The reported values and visual cause have not been verified.',
                         source='https://api.fda.gov/device/event.json?search=mdr_report_key:'+keys[0],
                         report_ids=keys, status=status, reviewed=False))
    summary = dict(batches=batches, hits=sum(counts.values()), model_hits=model_hits,
                   supplemental=sum(counts.values())-model_hits, unique_flagged_reports=len(distinct),
                   hit_status=dict(counts), hit_classes=dict(classes), probes=len(rows),
                   probes_by_status=dict(Counter(r['status'] for r in rows)))
    (out/'hits.tmp').replace(out/'hits.jsonl.gz')
    write(out/'cases.json', rows)
    write(out/'candidates.json', [r for r in rows if r['status']=='candidate'])
    write(out/'summary.json', summary)
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--watch', type=int, metavar='SECONDS')
    args = parser.parse_args()
    while True:
        compile_hits(args.root)
        if not args.watch:
            break
        time.sleep(args.watch)
