"""Run OMP_THREAD_LIMIT=1 .venv/bin/python vision/research_compact.py"""

import asyncio
import json
import random
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import research_design as base
from fontTools.ttLib import TTFont
from inter_design import FILES
from misread_fit import main as audit
from transfer import VIEWS, crops, face, font, infer

ROOT = Path("fonts/compact")
PANEL = json.loads(Path("research-site/public/panel.json").read_text())
FIELDS = [(r["text"], r["alternative"]) for r in PANEL] + base.FIELDS[-8:]
AXES = [
    (1.17, 1.4),
    (0.94, 1.08),
    (0.97, 1.07),
    (0, 52),
    (-15, 0),
    (-26, 0),
    (0, 37),
    (0, 55),
    (0.975, 1.035),
]


def make(p, w):
    arm, bar, period, flag, track, digits, stem, waist, width = p
    f = base.make((arm, bar, 1, period, 0, 12, flag, track, digits, width), w)
    for c in "B8":
        g = f["glyf"][f.getBestCmap()[ord(c)]]
        if c == "B":
            shifts = {
                0: -stem,
                1: -stem,
                20: -stem * 0.35,
                29: -stem * 0.35,
                30: -stem * 0.35,
                39: -stem * 0.35,
            }
        else:
            shifts = {
                i: waist * a
                for i, a in [
                    (6, 0.4),
                    (7, 0.8),
                    (8, 1),
                    (9, 1),
                    (10, 0.7),
                    (22, -0.7),
                    (23, -1),
                    (24, -1),
                    (25, -0.8),
                    (26, -0.4),
                ]
            }
        for i, delta in shifts.items():
            x, y = g.coordinates[i]
            g.coordinates[i] = round(x + delta), y
        g.recalcBounds(f["glyf"])
        name = f.getBestCmap()[ord(c)]
        f["hmtx"][name] = f["hmtx"][name][0], g.xMin
    return f


def score(job):
    p, full = job
    with TemporaryDirectory() as d:
        path = Path(d)
        for w in [400, 700]:
            f = make(p, w)
            f.flavor = None
            f.save(path / f"trial-{w}.woff2")
        terms = []
        images = []
        for i, row in enumerate(FIELDS):
            for j in range(1, 4) if full else [1 + i % 3]:
                terms.append(row)
                images.extend(crops(path, row[0], 137 + i * 4 + j, [VIEWS[j]]))
        raw = infer(images, numeric=False)
        font.cache_clear()
        face.cache_clear()
    misses = swaps = empty = 0
    for (truth, alt), got in zip(terms, raw, strict=True):
        misses += int(got != truth)
        swaps += int(got == alt)
        empty += int(not got)
    style = sum(
        ((x - (a + b) / 2) / (b - a)) ** 2 for x, (a, b) in zip(p, AXES, strict=True)
    )
    return {
        "p": p,
        "n": len(raw),
        "misses": misses,
        "swaps": swaps,
        "blank": empty,
        "style": style,
        "loss": misses + 4 * swaps + 0.4 * empty + style,
    }


def search():
    rng = random.Random(98213)
    queue = [tuple(round(rng.uniform(a, b), 3) for a, b in AXES) for _ in range(80)]
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for full in [False, True]:
            ranked = []
            seen = set()
            for step in range(3):
                seen.update(queue)
                ranked.extend(pool.map(score, [(p, full) for p in queue]))
                ranked.sort(key=lambda r: r["loss"])
                print(full, step, len(ranked), ranked[0], flush=True)
                queue = []
                for r in ranked[:2]:
                    for i, (a, b) in enumerate(AXES):
                        for sign in [-1, 1]:
                            p = list(r["p"])
                            p[i] = round(p[i] + sign * (b - a) / (3 * 2**step), 3)
                            if a <= p[i] <= b and tuple(p) not in seen:
                                seen.add(tuple(p))
                                queue.append(tuple(p))
            rows.extend(ranked)
            queue = [r["p"] for r in ranked[:20]]
    ROOT.mkdir(exist_ok=True)
    (ROOT / "search.json").write_text(
        json.dumps({"fields": FIELDS, "results": rows}, indent=2) + "\n"
    )
    return ranked


def package(p):
    files = {
        "OFL.txt": (FILES.parent / "LICENSE").read_text().rstrip().encode() + b"\n"
    }
    for w, style in [(400, "Regular"), (700, "Bold")]:
        f = make(p, w)
        family = "Hippocratic Compact"
        ps = "HippocraticCompact-" + style
        values = {
            1: family,
            2: style,
            3: "0.501;HIPC;" + ps,
            4: family + " " + style,
            5: "Version 0.501",
            6: ps,
        }
        for record in f["name"].names:
            if record.nameID in values:
                record.string = values[record.nameID].encode(record.getEncoding())
        f["OS/2"].achVendID = "HIPC"
        f["head"].fontRevision = 0.501
        for suffix, flavor in [("ttf", None), ("woff2", "woff2")]:
            name = f"Research-{w}.{suffix}"
            f.flavor = flavor
            f.save(ROOT / name)
            files[name] = (ROOT / name).read_bytes()
            exported = TTFont(ROOT / name)
            assert (
                exported["name"].getDebugName(6) == ps
                and exported["OS/2"].usWeightClass == w
            )
            assert all(ord(c) in exported.getBestCmap() for c in "µμ−Il10.")
    (ROOT / "OFL.txt").write_bytes(files["OFL.txt"])
    with ZipFile(ROOT / "HippocraticResearch.zip", "w") as z:
        for path, data in files.items():
            z.writestr(ZipInfo(path), data, compress_type=ZIP_DEFLATED)


def select(rows):
    for r in rows:
        package(r["p"])
        with TemporaryDirectory() as d:
            for w in (400, 700):
                shutil.copy(ROOT / f"Research-{w}.woff2", Path(d) / f"trial-{w}.woff2")
            asyncio.run(audit(Path(d).as_uri(), ROOT))
        result = json.loads((ROOT / "fit.json").read_text())
        if all(
            item[0] == "maude-17564476" and not item[2] for item in result["issues"]
        ):
            (ROOT / "selection.json").write_text(json.dumps(r, indent=2) + "\n")
            return
    raise ValueError("No finalist passed the scene audit")


if __name__ == "__main__":
    select(search())
