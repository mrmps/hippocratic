"""Assemble an offline evaluation candidate using prepared comparison assets."""
import csv
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from release_evidence import build

build()
nova = Path("fonts/nova")
lab = Path("artifacts/interlab")
files = {"index.html": Path("vision/release.html").read_bytes()}
for prefix, source in [("fonts", nova / "HippocraticNova.zip"), ("evidence", Path("dist/HippocraticEvidence.zip"))]:
    with ZipFile(source) as archive:
        for name in archive.namelist():
            files[f"{prefix}/{name}"] = archive.read(name)
for path in [Path("vision/nova-results.json"), lab / "medications.csv", lab / "widths.json", lab / "padding.json"]:
    files["evidence/" + path.name] = path.read_bytes()

report = json.loads(files["evidence/nova-results.json"])
assert report["winner"] == "V32"
assert [report["results"]["search"][k] for k in ("inter", "exact", "readings")] == [735, 748, 772]
assert [json.loads(files["evidence/padding.json"])["scores"][k] for k in ("inter", "exact")] == [263, 265]
with (lab / "medications.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 481
for font, raw in [("Inter", 938), ("Nova", 939)]:
    values = [(r[f"{font} {m}"], r["expected"]) for r in rows for m in ["0.8B", "2B"]]
    assert sum(a == b for a, b in values) == raw
    assert sum(re.sub(r"^(?:<think>\s*</think>\s*)+", "", a) == b for a, b in values) == 939
files["SHA256SUMS"] = "".join(
    f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
).encode()
bundle = nova / "HippocraticNova-0.400-rc1.zip"
with ZipFile(bundle, "w") as output:
    for name, data in sorted(files.items()):
        output.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
print(bundle, hashlib.sha256(bundle.read_bytes()).hexdigest())
