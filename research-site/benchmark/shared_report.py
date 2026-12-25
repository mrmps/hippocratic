"""Validate the distributed comparison and replay its paired scores without GPU access."""

import base64
import csv
import hashlib
import io
import json
import re
from pathlib import Path

from PIL import Image

root = Path("public")
data = json.loads((root / "shared.json").read_text())
fonts = [x["id"] for x in data["fonts"]]
models = ["small", "large"]
rows = data["rows"]
fresh = [r for r in rows if r["kind"] == "fresh"]
holdout = [r for r in rows if r["kind"] == "holdout"]
assert len(holdout) == 2048 and len({r["text"] for r in fresh + holdout}) == 4096
assert sorted(
    [{k: v for k, v in r.items() if k != "results"} for r in holdout],
    key=lambda r: r["seed"],
) == json.loads(Path("benchmark/shared_hold.json").read_text())
assert len(rows) == 4138 and len(fonts) == 11
prior = [r for r in rows if r["kind"] == "prior"]
assert len({r["text"] for r in fresh}) == len(fresh) == 2048
assert len(prior) == 42 and len({r["id"] for r in prior}) == 21
assert len({r["seed"] for r in rows}) == len(rows)
assert sorted(
    [{k: v for k, v in r.items() if k != "results"} for r in fresh],
    key=lambda r: r["seed"],
) == json.loads(Path("benchmark/shared_panel.json").read_text())
images = data["images"]
answers = {}
losses = {}
for r in rows:
    assert set(r["results"]) == set(fonts)
    for f, record in r["results"].items():
        digest = record["crop"]
        if digest not in answers:
            png = base64.b64decode(images[digest].split(",", 1)[1], validate=True)
            im = Image.open(io.BytesIO(png))
            assert (
                hashlib.sha256(im.tobytes() + str(im.size).encode()).hexdigest()[:24]
                == digest
            )
            answers[digest] = record
        assert answers[digest] == record
        for m in models:
            if record[m] != r["text"] == r["results"]["compact"][m]:
                losses[(str(r["seed"]), f, m)] = r
assert set(answers) == set(images)
with (root / "regressions.csv").open(newline="") as source:
    for item in csv.DictReader(source):
        f, m = item["font"], item["model"]
        r = losses.pop((item["seed"], f, m))
        assert r["results"]["compact"]["crop"] == item["compactCrop"]
        assert r["results"][f]["crop"] == item["otherCrop"]
        for expected, s in [
            (r["text"], item["truth"]),
            (r["results"][f][m], item["output"]),
        ]:
            assert s == expected or s == "'" + expected
        assert data["replayed"][f"{r['seed']}/{f}/{m}"] == bool(
            int(item["lossReproduced"])
        )
        assert int(item["lossReproduced"]) == int(
            item["compactReplay"] == item["truth"] != item["otherReplay"]
        )
assert not losses


def numeric(text):
    token = re.match(r"^[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?![0-9.,])", text)
    return token[0] if token else None


numeric_losses = set()
for r in rows:
    target = numeric(r["text"])
    if not target:
        continue
    for m in models:
        if numeric(r["results"]["compact"][m]) == target:
            for f in fonts:
                if numeric(r["results"][f][m]) != target:
                    numeric_losses.add((str(r["seed"]), f, m))
with (root / "numeric-audit.csv").open(newline="") as source:
    for item in csv.DictReader(source):
        if item["phase"] == "0" and item["numericLoss"] == "1":
            numeric_losses.remove((item["seed"], item["font"], item["model"]))
assert not numeric_losses

subsets = {"fresh": fresh, "holdout": holdout, "prior": prior}
for name, panel in (("fresh", fresh), ("holdout", holdout)):
    for key in ["size", "group"]:
        for v in sorted({r[key] for r in panel}):
            subsets[f"{name}/{v}"] = [r for r in panel if r[key] == v]
    for f in ["precision", "challenger", "lead"]:
        subsets[f"{name}/{f} changed"] = [
            r
            for r in panel
            if r["results"][f]["crop"] != r["results"]["compact"]["crop"]
        ]
with (root / "paired.csv").open("w", newline="") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "panel",
            "font",
            "model",
            "baseline",
            "n",
            "exact",
            "baselineExact",
            "gains",
            "losses",
            "ties",
            "listedAlternative",
            "newListedAlternative",
        ]
    )
    for label, panel in subsets.items():
        for f in fonts:
            for m in models:
                for b in ["compact", "inter", "arial"]:
                    pairs = [
                        (
                            r["results"][f][m],
                            r["results"][b][m],
                            r["text"],
                            r["alternative"],
                        )
                        for r in panel
                    ]
                    wins = sum(a == t != z for a, z, t, _ in pairs)
                    lost = sum(z == t != a for a, z, t, _ in pairs)
                    correct = sum(a == t for a, _, t, _ in pairs)
                    old = sum(z == t for _, z, t, _ in pairs)
                    assert correct - old == wins - lost
                    writer.writerow(
                        [
                            label,
                            f,
                            m,
                            b,
                            len(pairs),
                            correct,
                            old,
                            wins,
                            lost,
                            len(pairs) - wins - lost,
                            sum(a == alt for a, _, _, alt in pairs),
                            sum(a == alt != z for a, z, _, alt in pairs),
                        ]
                    )
print(len(answers), "unique crops, all outputs verified")
