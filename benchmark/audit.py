"""Validate all published inputs and recompute paired intervals by field."""

import hashlib
import json
from collections import Counter, defaultdict
from zipfile import ZipFile

import numpy as np
from evaluate import FONTS, TRIAL, VIEWS, P, cases, read
from PIL import Image


def summary(rows):
    fields = defaultdict(list)
    for r in rows:
        fields[r["field"]].append(
            int(r["hippocratic"] == r["text"]) - int(r["inter"] == r["text"])
        )
    diffs = np.array([np.mean(x) for x in fields.values()])
    rng = np.random.default_rng(2301)
    bounds = np.percentile(
        rng.choice(diffs, (10000, len(fields))).mean(1) * 100, [2.5, 97.5]
    )
    return {
        "n": len(rows),
        "fields": len(fields),
        "correct": {f: sum(r[f] == r["text"] for r in rows) for f in FONTS},
        "swaps": {
            f: sum(bool(r["misread"]) and r[f] == r["misread"] for r in rows)
            for f in FONTS
        },
        "blanks": {f: sum(not r[f] for r in rows) for f in FONTS},
        "wins": sum(r["hippocratic"] == r["text"] != r["inter"] for r in rows),
        "losses": sum(r["inter"] == r["text"] != r["hippocratic"] for r in rows),
        "gain_pp": round(float(diffs.mean() * 100), 3),
        "ci95_pp": bounds.round(3).tolist(),
    }


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert sha(P / "panel.json") == (
        "beb67ae5ba2c6f8aa796986684e5f88794fb10f483cb32795a68f154cfbece81"
        if TRIAL == "compact"
        else "97c08cc288049bd18173a88ec830929fc6fdbf42e5ec515a85c6d050e68557a5"
    )
    with ZipFile(P / "HippocraticResearch.zip") as z:
        assert not z.testzip()
        for w in (400, 700):
            name = f"Research-{w}.woff2"
            assert z.read(name) == (P / name).read_bytes()
    cs = cases()
    assert len(cs) == 160
    rows = read(P / "results.json")["rows"]
    expected = Counter(
        (i, str(size) + "px " + ("bold" if w == 700 else "regular"), reader)
        for i in range(len(cs))
        for size, _, w in VIEWS
        for reader in (
            ["Tesseract", "Qwen 0.8B", "Qwen 2B"] if size == 12 else ["Tesseract"]
        )
    )
    if TRIAL == "compact":
        expected.update(
            (i, "10px regular", r + " (10px stress)")
            for i in range(160)
            for r in ("Qwen 0.8B", "Qwen 2B")
        )
    assert expected == Counter((r["field"], r["view"], r["reader"]) for r in rows)
    used = set()
    for r in rows:
        assert all(r[k] == v for k, v in cs[r["field"]].items())
        for f in FONTS:
            assert isinstance(r[f], str)
            path = P / r[f + "Image"].lstrip("/")
            used.add(path)
            with Image.open(path) as im:
                assert (
                    im.mode == "L"
                    and hashlib.sha256(
                        im.tobytes() + str(im.size).encode()
                    ).hexdigest()[:24]
                    == path.stem
                )
    assert set((P / "inputs").glob("*.png")) == used
    stress = [r for r in rows if "stress" in r["reader"]]
    rows = [r for r in rows if "stress" not in r["reader"]]
    report = {}
    if stress:
        report["Exploratory 10px"] = {
            g: summary([r for r in stress if r["kind"] == g])
            for g in ("Synthetic", "Reconstruction")
        }
    for group in [
        "Synthetic",
        "Reconstruction",
        "dose",
        "lab",
        "medication",
        "identifier",
    ]:
        group_rows = [r for r in rows if group in (r["kind"], r["setting"])]
        report[group] = {}
        for name in ["Tesseract", "Qwen family", "Qwen 0.8B", "Qwen 2B"]:
            part = [
                r
                for r in group_rows
                if r["reader"] == name
                or (name == "Qwen family" and r["reader"].startswith("Qwen"))
            ]
            report[group][name] = summary(part)
    gates = [report["Synthetic"][name] for name in ["Tesseract", "Qwen family"]]
    report["threshold_met"] = all(
        r["gain_pp"] >= 5 and r["ci95_pp"][0] > 0 for r in gates
    )
    report["checksums"] = {
        p.name: sha(p)
        for p in sorted(P.iterdir())
        if p.is_file() and p.name != "summary.json"
    }
    (P / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["Synthetic"], report["threshold_met"])


if __name__ == "__main__":
    main()
