"""Apply the Jev-trained lexical model independently to every nonempty block.

Keep this separate from GPU receipts. A GPU false negative could otherwise
suppress an informative margin. An exact tie, empty vocabulary, mismatched
input, stale classifier and partial write must not look like verified coverage.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import math
import re

WORDS = re.compile(r'[a-z]{2,}')


def init(root):
    global vocab, bias, fingerprint
    raw = (root/'rank.json').read_bytes()
    rank = json.loads(raw)
    vocab, bias = rank['vocab'], rank['bias']
    fingerprint = hashlib.sha256(raw + Path(__file__).read_bytes()).hexdigest()


def score(task):
    path, receipt = task
    slug = path.name.removesuffix('.tsv.gz')
    out = path.parent.parent/'screen'
    meta = out/(slug+'.json')
    hits = out/(slug+'.tsv.gz')
    signature = [receipt['shard_sha256'], fingerprint]
    if meta.exists() and hits.exists():
        cached = json.loads(meta.read_text())
        if cached['signature']==signature and cached['rows']==receipt['rows']:
            return cached
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=signature[0]:
            raise ValueError(slug)
    tmp = hits.with_suffix('.part')
    count = rows = strong = 0
    with gzip.open(path, 'rt') as src, gzip.open(tmp,'wt') as dst:
        for rows, line in enumerate(src, 1):
            key, _, text = line.split('\t',2)
            weights = [vocab[w] for w in sorted(set(WORDS.findall(text.lower()))) if w in vocab]
            if not weights:
                continue
            total, length = zip(*weights)
            margin = bias + sum(total)/math.sqrt(sum(length))
            if margin >= -.7:
                count += 1
                strong += margin >= 0
                dst.write(f'{rows}\t{key}\t{margin:.7f}\n')
    if rows != receipt['rows']:
        raise ValueError(slug)
    tmp.replace(hits)
    data = dict(shard=slug,rows=rows,flags=count,strong=strong,signature=signature)
    tmp = meta.with_suffix('.tmp')
    tmp.write_text(json.dumps(data))
    tmp.replace(meta)
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('--workers',type=int,default=8)
    args = parser.parse_args()
    root = args.root
    manifest = json.loads((root/'manifest.json').read_text())
    (root/'screen').mkdir(exist_ok=True)
    jobs = [(root/'shards'/(slug+'.tsv.gz'),rec) for slug,rec in manifest['completed'].items()]
    jobs.sort(key=lambda p:-p[1]['rows'])
    with ProcessPoolExecutor(args.workers,initializer=init,initargs=(root,)) as pool:
        data = list(pool.map(score,jobs))
    summary = {k:sum(d[k] for d in data) for k in ('rows','flags','strong')}
    summary['shards'] = len(data)
    summary['complete'] = (len(data)==manifest['expected_parts'] and not manifest['errors']
                           and sum(r['records'] for _,r in jobs)==manifest['expected_records'])
    (root/'screen-summary.json').write_text(json.dumps(summary))
    print(summary)
