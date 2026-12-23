"""Verify cross-stage counts and export aggregate evidence without narratives."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_text())


def check(root):
    manifest = load(root/'manifest.json')
    source = load(root/'download.json')['results']['device']['event']
    receipts = manifest['completed']
    if (manifest['errors'] or len(receipts) != len(source['partitions']) or
            {r['file'] for r in receipts.values()} != {r['file'] for r in source['partitions']}):
        raise ValueError('Incomplete archive')
    totals = Counter()
    hashes = hashlib.sha256()
    for slug, receipt in sorted(receipts.items()):
        lexical = load(root/'screen'/(slug+'.json'))
        recall = load(root/'recall'/(slug+'.json'))
        if (receipt['rows'] != lexical['rows'] or receipt['rows'] != recall['rows'] or
                lexical['signature'][0] != receipt['shard_sha256'] or
                receipt['export_date'] != source['export_date']):
            raise ValueError(f'Mismatched inputs for {slug}')
        hashes.update((slug+' '+receipt['zip_sha256']+' '+receipt['shard_sha256']+'\n').encode())
        totals.update(records=receipt['records'], empty=receipt['without_text'], rows=receipt['rows'],
                      lexical_nonnegative=lexical['strong'], rule_matches=len(recall['matches']))
    if totals['records'] != source['total_records']:
        raise ValueError('Report total mismatch')
    work = root/'compiled'
    summary = load(work/'summary.json')
    classified = load(root/'classification.json')['summary']
    evals = load(work/'all-results.json')
    if classified['hits'] != summary['model_hits'] or classified['batches'] != summary['batches']:
        raise ValueError('Classification advanced during compilation. Capture a consistent snapshot.')
    if evals['cases'] != [dict(r, scores=s['scores']) for r,s in
                          zip(load(work/'cases.json'), evals['cases'], strict=True)]:
        raise ValueError('Stale rendering results')
    with gzip.open(work/'hits.jsonl.gz') as ledger:
        counts = Counter()
        seen = set()
        for line in ledger:
            hit = json.loads(line)
            counts[hit['batch'] if hit['batch'] in ('recall','screen') else 'model'] += 1
            seen.add(hit['id'])
    if (sum(counts.values()) != summary['hits'] or counts['model'] != classified['hits'] or
            seen != {key for row in evals['cases'] for key in row['report_ids']}):
        raise ValueError('Missing probe provenance')
    grouped = evals['cases']
    return dict(unique_pairs=len({(r['a'],r['b']) for r in grouped}),
                unique_candidate_reports=len({k for r in grouped if r['status']=='candidate'
                                              for k in r['report_ids']}),
                export_date=source['export_date'], source='https://api.fda.gov/download.json',
                partitions=len(receipts), archive_fingerprint=hashes.hexdigest(), archive=totals,
                inference=classified, flags_by_route=counts, unreviewed=summary,
                probe_checks=evals['totals'], font_hashes=evals['styles'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    args = parser.parse_args()
    result = check(args.root)
    print(json.dumps(result,indent=2))
