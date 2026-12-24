"""OMP_THREAD_LIMIT=1 .venv/bin/python vision/research_design.py from the repo root."""

import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from string import ascii_letters, digits
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import transfer
from fontTools.ttLib import TTFont
from inter_design import FILES
from shape_ocr import infer

ROOT = Path("fonts/research")


def read(key):
    return json.loads(Path("artifacts/transfer", key + ".json").read_text())


CASES = transfer.ORIGINAL + read("cases") + read("synthetic")[:8]
FIELDS = [(r["text"], r["misread"]) for r in CASES]
G03 = tuple(read("lock")["winner"]["p"]) + (0, 0, 1)
G02 = (1, 1, 1, 1, 0, 0, 0, 0, 0, 1)
# I arms, bar, stem, period, shoulder, rise, 1 flag, letter spacing,
# digit spacing and digit ink width. Spacing deltas are in 2048-em units.
RANGES = (
    (1, 1.48),
    (0.95, 1.06),
    (0.96, 1.05),
    (0.96, 1.12),
    (0, 0),
    (0, 20),
    (0, 60),
    (-8, 42),
    (-32, 36),
    (0.97, 1.045),
)


def make(p, w):
    f = transfer.master(p[:7], w)
    for c in ascii_letters + digits:
        name = f.getBestCmap()[ord(c)]
        g = f["glyf"][name]
        width = f["hmtx"][name][0]
        delta = round(p[7] if c.isalpha() else p[8])
        if c.isdigit():
            for i, (x, y) in enumerate(g.coordinates):
                g.coordinates[i] = round(width / 2 + (x - width / 2) * p[9]), y
        g.coordinates.translate((delta // 2, 0))
        g.recalcBounds(f["glyf"])
        f["hmtx"][name] = width + delta, g.xMin
    for table in f["cmap"].tables:
        if table.isUnicode() and 0xB5 in table.cmap:
            table.cmap[0x3BC] = table.cmap[0xB5]
    f["OS/2"].recalcUnicodeRanges(f)
    return f


MARKERS = [
    (r["text"], r["misread"])[::direction]
    for r in read("synthetic")[8:32]
    for direction in [1, -1]
]


def score(job):
    p, full = job
    with TemporaryDirectory() as d:
        key = Path(d)
        for w in [400, 700]:
            f = make(p, w)
            f.flavor = None
            f.save(key / f"trial-{w}.woff2")
        terms = []
        images = []
        for i, pair in enumerate(MARKERS if full == "markers" else FIELDS):
            for j in range(1, 4) if full else [1 + i % 3]:
                terms.append(pair)
                images.extend(
                    transfer.crops(key, pair[0], 1430 + i * 4 + j, [transfer.VIEWS[j]])
                )
        raw = infer(images, numeric=False)
        transfer.font.cache_clear()
        transfer.face.cache_clear()
    misses = swaps = blanks = 0
    for (s, alt), got in zip(terms, raw, strict=True):
        misses += int(s != got)
        swaps += int(got == alt)
        blanks += int(not got)
    cost = sum(
        ((v - (a + b) / 2) / (b - a)) ** 2 for v, (a, b) in zip(p, RANGES) if a != b
    )
    return {
        "p": p,
        "misses": misses,
        "swaps": swaps,
        "blanks": blanks,
        "n": len(raw),
        "style": cost,
        "loss": misses + 1.5 * swaps + 0.25 * blanks + cost * (1.6 if full else 0.75),
    }


def search():
    rng = random.Random(931)
    seen = {G02, G03}
    trials = [G03, G02] + [
        tuple(round(rng.uniform(a, b), 3) for a, b in RANGES) for _ in range(86)
    ]
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for step in range(3):
            seen.update(trials)
            rows.extend(pool.map(score, [(p, False) for p in trials]))
            rows.sort(key=lambda r: r["loss"])
            print(step, len(rows), rows[0], flush=True)
            trials = []
            for r in rows[:4]:
                for j, (a, b) in enumerate(RANGES):
                    for sign in [-1, 1]:
                        p = list(r["p"])
                        p[j] = round(p[j] + sign * (b - a) / (4 * 2**step), 3)
                        if a <= p[j] <= b and tuple(p) not in seen:
                            seen.add(tuple(p))
                            trials.append(tuple(p))
        final = list(dict.fromkeys([r["p"] for r in rows[:24]] + [G03, G02]))
        ranked = sorted(
            pool.map(score, [(p, True) for p in final]), key=lambda r: r["loss"]
        )
        seen = set(final)
        for step in range(3):
            neighbors = []
            for r in ranked[:3]:
                for j, (a, b) in enumerate(RANGES):
                    for sign in [-1, 1]:
                        p = list(r["p"])
                        p[j] = round(p[j] + sign * (b - a) / (3 * 2**step), 3)
                        if a <= p[j] <= b and tuple(p) not in seen:
                            seen.add(tuple(p))
                            neighbors.append((tuple(p), True))
            ranked.extend(pool.map(score, neighbors))
            ranked.sort(key=lambda r: r["loss"])
            print("full", step, len(ranked), ranked[0], flush=True)
    ROOT.mkdir(exist_ok=True, parents=True)
    (ROOT / "search.json").write_text(
        json.dumps({"fields": FIELDS, "search": rows, "final": ranked}, indent=2) + "\n"
    )
    return rerank(ranked)


def rerank(ranked):
    pool_rows = ranked[:16] + [r for r in ranked[16:] if tuple(r["p"]) in [G02, G03]]
    with ProcessPoolExecutor(8) as pool:
        results = []
        for broad, ct in zip(
            pool_rows,
            pool.map(score, [(r["p"], "markers") for r in pool_rows]),
            strict=True,
        ):
            results.append(
                {
                    "p": ct["p"],
                    "clinical": broad,
                    "markers": ct,
                    "loss": broad["loss"] + 0.5 * (ct["loss"] - 1.6 * ct["style"]),
                }
            )
    results.sort(key=lambda r: r["loss"])
    (ROOT / "selection.json").write_text(
        json.dumps({"fields": MARKERS, "ranking": results}, indent=2) + "\n"
    )
    print(results[0])
    return results[0]["p"]


def package(p):
    files = {
        "OFL.txt": (FILES.parent / "LICENSE").read_text().rstrip().encode() + b"\n"
    }
    for w, style in [(400, "Regular"), (700, "Bold")]:
        f = make(p, w)
        family = "Hippocratic Research"
        ps = "HippocraticResearch-" + style
        values = {
            1: family,
            2: style,
            3: "0.500;HIPR;" + ps,
            4: family + " " + style,
            5: "Version 0.500",
            6: ps,
        }
        for record in f["name"].names:
            if record.nameID in values:
                record.string = values[record.nameID].encode(record.getEncoding())
        f["OS/2"].achVendID = "HIPR"
        f["head"].fontRevision = 0.5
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


if __name__ == "__main__":
    package(search())
