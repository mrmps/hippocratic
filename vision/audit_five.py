"""Replay the new readings from source pixels and the two original MLX caches."""

import csv
import gzip
import json

from confirm_five import FROZEN, frozen
from inter_search import ART, SCENES, TARGETS, WEB
from nova_audit import audit, counts, verify_crop

plan, names = frozen()
cases = {r["id"]: r for r in json.loads(FROZEN.read_text())}
original = json.loads((WEB / "writing.json").read_text())["cases"]
prior = [c[field] for c in original for field in ("text", "mistakenFor")]
with (ART / "medications.csv").open(newline="") as f:
    prior.extend(v for r in csv.DictReader(f) for v in r["expected"].split(" | "))


def normalized(s):
    return "".join(s.casefold().split())


assert {normalized(c["text"]) for c in cases.values()}.isdisjoint(
    map(normalized, prior)
)
with gzip.open(ART / "round5-search.jsonl.gz", "rt") as source:
    for r in map(json.loads, source):
        assert TARGETS[r["id"], r["place"]] == r["target"]
        verify_crop(
            "round5",
            r["id"],
            r["place"],
            r["name"],
            r["target"],
            r["outputs"],
            r["hash"],
            r["boxes"],
            SCENES,
        )

groups = {}
with (ART / "unseen.csv").open(newline="") as f:
    for r in csv.DictReader(f):
        i, p, n, t = (r[k] for k in ("case", "setting", "font", "expected"))
        assert cases[i]["text"] == t and p in cases[i]["appearsIn"]
        values = [r[m] for m in ("0.8B", "2B")]
        verify_crop(
            "confirmation",
            i,
            p,
            n,
            t,
            values,
            r["scene_sha256"],
            json.loads(r["boxes"]),
            SCENES,
        )
        group = groups.setdefault((i, p), {})
        assert n not in group
        group[n] = r
assert len(groups) == 400 and all(set(group) == set(names) for group in groups.values())
(ART / "round5-audit.csv.gz").write_bytes(
    gzip.compress(audit.getvalue().encode(), mtime=0)
)
print(counts)
