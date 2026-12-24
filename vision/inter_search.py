"""Run from repo root. See README for search, paired comparison and frozen inputs."""

import asyncio
import csv
import gzip
import hashlib
import io
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path("dist/interlab")
ROOT.mkdir(exist_ok=True)
SCENES = ROOT / "scenes"
SCENES.mkdir(exist_ok=True)
WEB = Path("web/public")
BENCH = json.loads((WEB / "bench.json").read_text())
HELD = set(BENCH["held"])
REF = json.loads(gzip.decompress(Path("vision/table/crops.json.gz").read_bytes()))
TARGETS = {
    (i, p): t
    for i, p, f, _, idx, t, *_ in BENCH["rows"]
    if f == "Inter" and not BENCH["images"][idx][4]
}
held_text = {
    s.casefold() for (i, p), t in TARGETS.items() if i in HELD for s in t.split(" | ")
}
overlap = {
    i
    for (i, p), t in TARGETS.items()
    if i not in HELD and any(s.casefold() in held_text for s in t.split(" | "))
}


def split(i, p):
    if f"{i}~{p}~Inter" in REF["excluded"]:
        return "excluded"
    if i in HELD:
        return "held"
    if i in overlap:
        return "overlap"
    return "search"


def rows(phase):
    with (ROOT / (phase + ".jsonl")).open() as source:
        yield from map(json.loads, source)


async def capture(phase, names):
    import clinical_capture as cap

    cases = [
        c
        for c in json.loads((WEB / "writing.json").read_text())["cases"]
        if not c.get("synthetic")
    ]
    cap.SITE, cap.DEST = ROOT, SCENES
    css = Path("dist/room/faces.css").read_text().replace("url(", "url(../room/")
    for n in names:
        if n == "Inter":
            continue
        for w in [400, 700]:
            assert (ROOT / f"{n}-{w}.woff2").is_file()
            css += f"@font-face{{font-family:{n};font-weight:{w};src:url({n}-{w}.woff2)}}\n"
            css += f"@font-face{{font-family:{n};font-weight:{w};src:url(../room/inter-greek-{w}-normal.woff2);unicode-range:U+0370-03FF;}}\n"
    (ROOT / "faces.css").write_text(css)
    jobs = list(cap.jobs(cases))
    cap.FONTS.extend(n for n in names if n != "Inter")
    batches = []
    for pos in range(0, len(jobs), 16):
        chunk = jobs[pos : pos + 16]
        for name in names:
            batch = []
            for slot, r in enumerate(chunk):
                if r["font"] != "Inter":
                    continue
                train = split(r["id"], r["p"]) == "search"
                if phase != "control" and train != (phase != "test"):
                    continue
                batch.append(dict(r, font=name, slot=slot))
            if batch:
                # Keep the original neighbors. Removing them changes compositing on meters.
                present = {r["slot"]: r for r in batch}
                batch = [
                    present.get(slot, dict(r, slot=slot))
                    for slot, r in enumerate(chunk)
                ]
                batches.append(batch)
    pending = iter(batches)
    async with cap.async_playwright() as pw:
        browser = await pw.chromium.launch()
        with (ROOT / (phase + ".jsonl")).open("w") as out:
            await asyncio.gather(
                *(cap.worker(browser, cases, pending, out) for _ in range(8))
            )
        await browser.close()
    records = list(rows(phase))
    records = [
        r
        for r in records
        if r["font"] in names
        and (
            phase == "control"
            or (split(r["id"], r["p"]) == "search") == (phase != "test")
        )
    ]
    (ROOT / (phase + ".jsonl")).write_text(
        "".join(json.dumps(r) + "\n" for r in records)
    )
    print(phase, len(records), "renders", flush=True)
    if phase == "control":
        mismatch = [
            r
            for r in records
            if REF["hashes"][r["id"] + "~" + r["p"] + "~Inter"] != r["key"]
        ]
        print("Inter pixel mismatches", len(mismatch), flush=True)
        assert len(records) == 583 and not mismatch


def read(phase):
    import crop_reads as cr

    items = []
    for r in rows(phase):
        k = "~".join([r["id"], r["p"], r["font"]])
        items.append((k, r["key"], cr.padded_boxes(k, r["boxes"])))
    crops, tasks, rects = cr.prepare(items, SCENES)
    model = "2b" if "--2b" in sys.argv else "08b"
    path = cr.CACHE / (model + ".jsonl")
    cr.infer(crops, path)
    answers = cr.reads(path)
    out = {}
    for key, tokens in tasks.items():
        sep = " " if key.startswith("maude-772389~meter~") else " | "
        out[key] = [sep.join(answers[t] for t in tokens), rects[key]]
    (ROOT / f"{phase}-{model}.json").write_text(json.dumps(out))


ART = Path("artifacts/interlab")


def scored(phase):
    models = [
        json.loads((ROOT / f"{phase}-{m}.json").read_text()) for m in ("08b", "2b")
    ]
    control = {(r["id"], r["p"]): r for r in rows("control")}
    for r in rows(phase):
        i, p, n = r["id"], r["p"], r["font"]
        key = f"{i}~{p}~{n}"
        t = TARGETS[i, p]
        assert t == r["expected"] and models[0][key][1] == models[1][key][1]
        yield {
            "name": n,
            "id": i,
            "place": p,
            "target": t,
            "outputs": [m[key][0] for m in models],
            "base": REF["rows"][f"{i}~{p}~Inter"],
            "boxes": models[0][key][1],
            "hash": r["key"],
            "newClip": bool(r.get("clipped") and not control[i, p].get("clipped")),
            "split": split(i, p),
        }


def metrics(data):
    bycase = defaultdict(list)
    wins = losses = clips = 0
    models = [0, 0]
    baseline = [0, 0]
    for r in data:
        clips += int(r["newClip"])
        for j, (result, reference) in enumerate(
            zip(r["outputs"], r["base"], strict=True)
        ):
            hit = result == r["target"]
            old = reference == r["target"]
            models[j] += hit
            baseline[j] += old
            bycase[r["id"]].append(hit)
            wins += int(hit and not old)
            losses += int(old and not hit)
    rate = 100 * mean(mean(v) for v in bycase.values())
    return {
        "cases": len(bycase),
        "readings": len(data) * 2,
        "exact": sum(models),
        "inter": sum(baseline),
        "perModel": models,
        "interPerModel": baseline,
        "caseAccuracy": round(rate, 5),
        "wins": wins,
        "losses": losses,
        "newClips": clips,
    }


def rank(phases):
    from inter_design import DESIGNS

    results = []
    records = defaultdict(list)
    for idx, phase in enumerate(phases, 1):
        judge = json.loads((ART / f"round{idx}.json").read_text())
        scores = judge["scores"]
        for r in scored(phase):
            assert r["split"] == "search"
            records[r["name"]].append(r)
        for code, n in judge["order"].items():
            if n == "Inter":
                continue
            assert all(
                hashlib.sha256((ROOT / f"{n}-{w}.woff2").read_bytes()).hexdigest()
                == judge["hashes"][f"{code}-{w}"]
                for w in (400, 700)
            )
            data = records[n]
            assert len(data) == len({(r["id"], r["place"]) for r in data}) == 386
            m = metrics(data)
            reward = m["caseAccuracy"] - 0.5 * (10 - scores[n]) - 2 * m["newClips"]
            results.append(
                dict(
                    name=n,
                    phase=phase,
                    parameters=DESIGNS[n],
                    visual=scores[n],
                    interVisual=scores["Inter"],
                    eligible=scores[n] >= scores["Inter"] and not m["newClips"],
                    reward=round(reward, 5),
                    **m,
                )
            )
    results.sort(key=lambda m: (m["eligible"], m["reward"], m["exact"]), reverse=True)
    for m in results:
        print(m["name"], m["exact"], m["wins"], m["losses"], m["newClips"], m["reward"])
    return results, records


def select(phases):
    results, records = rank(phases)
    assert results[0]["eligible"]
    winner = results[0]["name"]
    report = {
        "winner": winner,
        "overlap": sorted(overlap),
        "held": sorted(HELD),
        "split": "Hold out all benchmark test IDs and quarantine training cases sharing either label (case folded).",
        "reward": "Mean per-case exact percent - 0.5 * (10 - blind visual score) - 2 * new overflow flags. Require zero new flags and visual >= Inter.",
        "target": "At least four net fixes on 284 paired held-out readings, with no new layout overflow flags.",
        "rounds": phases,
        "candidates": results,
    }
    (ROOT / "selection.json").write_text(json.dumps(report, indent=2) + "\n")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "variant",
            "case",
            "setting",
            "expected",
            "0.8B",
            "2B",
            "Inter 0.8B",
            "Inter 2B",
            "newOverflow",
            "rgb_sha256",
        ]
    )
    for n in sorted(records):
        for r in sorted(records[n], key=lambda r: (r["id"], r["place"])):
            writer.writerow(
                [
                    n,
                    r["id"],
                    r["place"],
                    r["target"],
                    *r["outputs"],
                    *r["base"],
                    r["newClip"],
                    r["hash"],
                ]
            )
    (ART / "search.csv.gz").write_bytes(gzip.compress(buf.getvalue().encode(), mtime=0))


def paired_interval(data):
    # Resample whole cases so that neither the two model sizes nor repeated
    # placements are treated as independent observations.
    from random import Random

    grouped = defaultdict(list)
    for r in data:
        if r["split"] == "held":
            for a, b in zip(r["outputs"], r["base"]):
                grouped[r["id"]].append(int(a == r["target"]) - int(b == r["target"]))
    groups = list(grouped.values())
    rng = Random(400)
    deltas = []
    for _ in range(10000):
        sample = rng.choices(groups, k=len(groups))
        deltas.append(100 * sum(map(sum, sample)) / sum(map(len, sample)))
    deltas.sort()
    return {
        "unit": "case ID",
        "resamples": len(deltas),
        "percentile95Points": [round(deltas[k], 3) for k in (249, 9749)],
    }


def pack():
    report = json.loads((ROOT / "selection.json").read_text())
    n = report["winner"]
    data = [
        r for r in scored(report["candidates"][0]["phase"]) if r["name"] == n
    ] + list(scored("test"))
    assert len(data) == 583 and {(r["id"], r["place"]) for r in data} == set(TARGETS)
    buf = bytearray(b"HIPPO5")
    images = []
    output = []
    for r in sorted(data, key=lambda r: (r["id"], r["place"])):
        assert r["name"] == n
        raw = (SCENES / (r["hash"] + ".webp")).read_bytes()
        output.append(
            [
                r["id"],
                r["place"],
                "Nova",
                "a",
                len(images),
                r["target"],
                *r["outputs"],
                0,
            ]
        )
        images.append([r["hash"], "nova.bin", len(buf), len(raw), None, r["boxes"]])
        buf.extend(raw)
    table = Path("vision/table")
    (table / "nova.bin").write_bytes(buf)
    manifest = {"rows": output, "images": images, "prompts": [REF["prompt"]]}
    (table / "nova.json.gz").write_bytes(
        gzip.compress(json.dumps(manifest, separators=(",", ":")).encode(), mtime=0)
    )
    report["results"] = {
        s: metrics(
            [
                r
                for r in data
                if r["split"] != "excluded" and (s == "all" or r["split"] == s)
            ]
        )
        for s in ("search", "held", "overlap", "all")
    }
    report["heldBootstrap"] = paired_interval(data)
    report["heldChanges"] = [
        r
        for r in data
        if r["split"] == "held"
        and any(
            (a == r["target"]) != (b == r["target"])
            for a, b in zip(r["outputs"], r["base"])
        )
    ]
    Path("vision/nova-results.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    )
    print(report["results"])


if __name__ == "__main__":
    if sys.argv[1] == "capture":
        asyncio.run(capture(sys.argv[2], sys.argv[3:]))
    elif sys.argv[1] == "read":
        read(sys.argv[2])
    elif sys.argv[1] == "rank":
        rank(sys.argv[2:])
    elif sys.argv[1] == "select":
        select(sys.argv[2:])
    elif sys.argv[1] == "pack":
        pack()
    else:
        raise SystemExit("Choose capture, read, rank, select or pack")
