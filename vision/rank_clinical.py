"""Paired comparisons with the frozen Hippocratic 0.102 clinical results."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT=Path('dist/climb')
def read(path):
    with path.open() as f:
        yield from map(json.loads,f)


def summary(path):
    prior={(r['id'],r['p']):r for r in read(Path('dist/benchmark/clinical/manifest.jsonl')) if r['font']=='Hippocratic'}
    models=[{(r['key'],r['prompt']):r['read'] for r in read(ROOT/m)} for m in ['08b.jsonl','2b.jsonl']]
    results=defaultdict(lambda:[0]*8)
    for r in read(path):
        b=prior[r['id'],r['p']]
        expected=r['expected']
        assert expected==b['expected'] and r['prompt']==b['prompt']
        for j,answers in enumerate(models):
            a=answers[b['key'],b['prompt']]
            x=answers.get((r['key'],r['prompt']))
            if x is None:raise ValueError('Missing reading for '+r['key'])
            v=results[r['font']]
            v[0]+=1
            v[1]+=x==expected
            v[2]+=x==expected!=a
            v[3]+=a==expected!=x
            v[4+j]+=int(x==expected)-int(a==expected)
            def words(t):return ''.join(t.replace('|','').split())
            v[6]+=int(words(x)==words(expected))-int(words(a)==words(expected))
            v[7]+=int(x==expected)-int(a==expected) if ' | ' not in expected else 0
    for name,v in sorted(results.items(),key=lambda kv:(kv[1][3]-kv[1][2],kv[0])):
        yield [path.stem,name,*v]


if __name__=='__main__':
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['round','font','reads','exact','wins','losses','delta08','delta2','ignoring_spaces_and_bar_delta','single_field_delta'])
    for p in sys.argv[1:]:
        writer.writerows(summary(Path(p)))
