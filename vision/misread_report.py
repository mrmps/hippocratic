"""Verify inference artifacts and publish pixel-matched proof files for the Next app."""

import csv
import hashlib
import io
import json
import shutil
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from misreads import (
    BASE,
    CONDITIONS,
    OUT,
    candidates,
    comparable,
    design,
    generate,
    ranking,
    score,
    tasks,
)
from PIL import Image

PUBLIC = Path("web/public/misreads")
CASES = Path("vision/misreads.json")


def audit(job):
    name, params, stage, records = job
    images = generate((name, tuple(params) if params else None, stage))
    for (*row, im), stored in zip(images, records, strict=True):
        assert row == stored[:-1] and len(stored[-1]) == 2, stored
        if stage == "evaluate":
            dest = PUBLIC / (row[-1] + ".png")
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            assert (
                hashlib.sha256(
                    Image.open(io.BytesIO(buf.getvalue())).tobytes()
                ).hexdigest()
                == row[-1]
            )
            dest.write_bytes(buf.getvalue())


def trial_fonts(name, params, folder, builder=design):
    for weight in [400, 700]:
        f = builder(params, weight)
        for record in f["name"].names:
            style = "Regular" if weight == 400 else "Bold"
            family = "Hippocratic Trial " + name
            ps = family.replace(" ", "") + "-" + style
            value = {
                1: family,
                2: style,
                3: "0.401;HIPT;" + ps,
                4: family + " " + style,
                5: "Version 0.401",
                6: ps,
                16: family,
                17: style,
            }.get(record.nameID)
            if value:
                record.string = value.encode(record.getEncoding())
        for table in f["cmap"].tables:
            if table.isUnicode() and 0xB5 in table.cmap:
                table.cmap[0x3BC] = table.cmap[0xB5]
        f["OS/2"].recalcUnicodeRanges(f)
        f["head"].fontRevision = 0.401
        f.save(folder / f"trial-{weight}.woff2")


def publish():
    PUBLIC.mkdir(exist_ok=True, parents=True)
    cases = {r["id"]: r for r in json.loads(CASES.read_text())}
    train = {
        s
        for stage in ("search", "signs")
        for _, a, b, _ in tasks(stage)
        for s in (a, b)
    }
    test = {s for _, a, b, _ in tasks("evaluate") for s in (a, b) if s}
    assert not train & test, train & test
    design_log, cache, checks = [], {}, Counter()
    with ProcessPoolExecutor(max_workers=12) as pool:
        for stage in ("search", "refine", "signs", "evaluate"):
            run = json.loads((OUT / (stage + ".json")).read_text())
            assert run["params"] == {k: list(v) for k, v in candidates(stage).items()}
            names = (BASE if stage in ("search", "evaluate") else []) + list(
                run["params"]
            )
            assert list(run["scores"]) == names
            jobs = []
            for name in names:
                rows = [r for r in run["rows"] if r[6] == name]
                assert score(rows) == run["scores"][name]
                jobs.append((name, run["params"].get(name), stage, rows))
                if stage != "evaluate":
                    design_log.append(dict(stage=stage, name=name, **score(rows)))
            list(pool.map(audit, jobs))
            for key, layout, cond, side, text, alt, name, token, outputs in run["rows"]:
                assert cache.setdefault(token, outputs) == outputs
                for out in outputs:
                    checks["readings"] += 1
                    if text.startswith("<") and out == text + ">":
                        checks[stage + " bracket completions"] += 1
                    if (
                        not out
                        or "\n" in out
                        or "<think>" in out
                        or len(out) > 2 * len(text) + 5
                    ):
                        checks["format flags"] += 1
                    if out != text and comparable(out) == comparable(text):
                        checks["minus variants"] += 1
    name, params = next(iter(run["params"].items()))
    trial_fonts(name, params, PUBLIC)
    proof = {}
    with (PUBLIC / "readings.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "case",
                "stratum",
                "source",
                "layout",
                "condition",
                "direction",
                "target",
                "alternative",
                "font",
                "rgb_sha256",
                "0.8B",
                "2B",
            ]
        )
        for key, layout, cond, side, text, alt, font, token, pair in run["rows"]:
            case = cases.get("pump" if key.startswith("pump-") else key)
            group = case["group"] if case else "Medication"
            w.writerow(
                [
                    key,
                    group,
                    case["source"] if case else "",
                    layout,
                    cond,
                    side,
                    text,
                    alt,
                    font,
                    token,
                    *pair,
                ]
            )
            item = proof.setdefault(
                (key, layout, cond, side),
                {
                    "key": key,
                    "layout": layout,
                    "cond": cond,
                    "side": side,
                    "text": text,
                    "alt": alt,
                    "group": group,
                    "fonts": {},
                },
            )
            item["fonts"][font] = [token, *pair]
    assert all(list(r["fonts"]) == names for r in proof.values())
    groups = ["Physician", "Mechanism", "Transfer", "Medication"]
    rows = sorted(
        proof.values(),
        key=lambda r: (
            groups.index(r["group"]),
            r["side"],
            list(CONDITIONS).index(r["cond"]),
            r["key"],
        ),
    )
    payload = {
        "rows": rows,
        "cases": cases,
        "designs": design_log,
        "candidate": name,
        "params": params,
        "conditions": CONDITIONS,
        "parent": min(ranking("search") + ranking("refine"))[1],
        "checks": checks,
        "unique": len(cache),
    }
    if (OUT / "sensitivity.json").exists():
        replay = json.loads((OUT / "sensitivity.json").read_text())
        assert all(row[:-1] in run["rows"] for row in replay["rows"])
        payload["replay"] = {k: replay[k] for k in ["flips", "readings", "comparisons"]}
    if (OUT / "fit.json").exists():
        fit = json.loads((OUT / "fit.json").read_text())
        payload["fit"] = {
            "rows": fit["rows"],
            "flagged": sum(r[2] for r in fit["issues"]),
        }
    (PUBLIC / "report.json").write_text(json.dumps(payload, separators=(",", ":")))
    shutil.copyfile("fonts/nova/OFL.txt", PUBLIC / "OFL.txt")
    with ZipFile(OUT / "proof.zip", "w", ZIP_DEFLATED) as z:
        for file in [
            "report.json",
            "readings.csv",
            "trial-400.woff2",
            "trial-700.woff2",
            "OFL.txt",
        ]:
            z.write(PUBLIC / file, file)
        for token in sorted({r[7] for r in run["rows"]}):
            z.write(PUBLIC / (token + ".png"), token + ".png")
        z.write(CASES, CASES.name)
        for extra in [
            "search.json",
            "refine.json",
            "signs.json",
            "evaluate.json",
            "blind-1.png",
            "visual.json",
            "fit.json",
            "sensitivity.json",
        ]:
            if (OUT / extra).exists():
                z.write(OUT / extra, extra)
    print(len(proof), "comparisons", len(cache), "distinct inputs", checks)
    print(run["scores"])


if __name__ == "__main__":
    publish()
