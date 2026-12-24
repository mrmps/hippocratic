"""Freeze a challenger before any new observations. Never score on the RC1 holdout."""

import asyncio
import csv
import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

from inter_search import ART, ROOT, SCENES, metrics, paired_interval, rows, scored

FROZEN = Path("vision/unseen.json")
PLAN = ART / "round5-plan.json"


def select():
    from round_five import TRIALS

    judge = json.loads((ART / "round5.json").read_text())
    visual = judge["scores"]
    candidates = []
    targets = sorted(
        [r for r in scored("fourth") if r["name"] == "V32"] + list(scored("fifth")),
        key=lambda r: (r["name"], r["id"], r["place"]),
    )
    for name in ["V32", *TRIALS]:
        code = next(k for k, v in judge["order"].items() if v == name)
        for weight in [400, 700]:
            font = ROOT / f"{name}-{weight}.woff2"
            assert (
                hashlib.sha256(font.read_bytes()).hexdigest()
                == judge["hashes"][f"{code}-{weight}"]
            )
        group = [r for r in targets if r["name"] == name]
        assert len(group) == len({(r["id"], r["place"]) for r in group}) == 386
        assert all(r["split"] == "search" for r in group)
        m = metrics(group)
        score = m["caseAccuracy"] - 0.5 * (10 - visual[name]) - 2 * m["newClips"]
        eligible = (
            visual[name] >= max(visual["V32"], visual["Inter"]) and not m["newClips"]
        )
        candidates.append(
            dict(
                name=name,
                visual=visual[name],
                eligible=eligible,
                reward=round(score, 5),
                **m,
            )
        )
    candidates.sort(
        key=lambda m: (m["eligible"], m["reward"], m["exact"]), reverse=True
    )
    leader = candidates[0]
    finalist = (
        leader["name"] if leader["eligible"] and leader["exact"] >= 748 else "V32"
    )
    plan = {
        "finalist": finalist,
        "candidates": candidates,
        "sha256": hashlib.sha256(FROZEN.read_bytes()).hexdigest(),
        "minimumExact": 792,
        "minimumNetGain": 12,
        "minimumLowerBound": 0,
        "criteria": "Require >=99% exact, >=1.5 percentage points gain, positive lower case bootstrap bound and no new clips.",
    }
    PLAN.write_text(json.dumps(plan, indent=2) + "\n")
    (ART / "round5-search.jsonl.gz").write_bytes(
        gzip.compress(
            "".join(json.dumps(t, sort_keys=True) + "\n" for t in targets).encode(),
            mtime=0,
        )
    )
    print(
        finalist,
        [(m["name"], m["visual"], m["exact"], m["eligible"]) for m in candidates],
    )


def frozen():
    plan = json.loads(PLAN.read_text())
    assert hashlib.sha256(FROZEN.read_bytes()).hexdigest() == plan["sha256"]
    return plan, sorted({"Inter", "V32", plan["finalist"]})


async def capture():
    import clinical_capture as cap

    _, names = frozen()
    cases = json.loads(FROZEN.read_text())
    assert (
        len(cases) == len({"".join(c["text"].casefold().split()) for c in cases}) == 100
    )
    cap.SITE, cap.DEST = ROOT, SCENES
    css = Path("dist/room/faces.css").read_text().replace("url(", "url(../room/")
    for name in names:
        if name == "Inter":
            continue
        for w in [400, 700]:
            css += f"@font-face{{font-family:{name};font-weight:{w};src:url({name}-{w}.woff2)}}"
            css += f"@font-face{{font-family:{name};font-weight:{w};src:url(../room/inter-greek-{w}-normal.woff2);unicode-range:U+0370-03FF}}"
    (ROOT / "faces.css").write_text(css)
    jobs = [r for r in cap.jobs(cases) if r["font"] == "Inter"]
    assert len(jobs) == 400
    cap.FONTS.extend(names[1:])
    batches = iter(
        [
            [dict(r, font=name) for r in jobs[i : i + 16]]
            for i in range(0, 400, 16)
            for name in names
        ]
    )
    async with cap.async_playwright() as pw:
        browser = await pw.chromium.launch()
        with (ROOT / "unseen.jsonl").open("w") as out:
            await asyncio.gather(
                *(cap.worker(browser, cases, batches, out) for _ in range(5))
            )
        await browser.close()
    data = list(rows("unseen"))
    assert len(data) == len(names) * 400 and all(
        len(r["boxes"]) == 1 and not r.get("clipped") for r in data
    )


def report():
    plan, names = frozen()
    models = [
        json.loads((ROOT / f"unseen-{m}.json").read_text()) for m in ("08b", "2b")
    ]
    index = {(r["id"], r["p"], r["font"]): r for r in rows("unseen")}
    assert len(index) == 400 * len(names)
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        ["case", "setting", "font", "expected", "0.8B", "2B", "scene_sha256", "boxes"]
    )
    summary = {}
    for font in names:
        records = []
        for i, p, n in sorted(index):
            if n != font:
                continue
            r = index[i, p, n]
            assert (
                not r.get("clipped")
                and r["expected"] == index[i, p, "Inter"]["expected"]
            )
            key = f"{i}~{p}~{n}"
            outputs = [m[key][0] for m in models]
            assert models[0][key][1] == models[1][key][1]
            writer.writerow(
                [
                    i,
                    p,
                    n,
                    r["expected"],
                    *outputs,
                    r["key"],
                    json.dumps(models[0][key][1]),
                ]
            )
            records.append(
                {
                    "id": i,
                    "target": r["expected"],
                    "outputs": outputs,
                    "split": "held",
                    "newClip": False,
                    "base": [m[f"{i}~{p}~Inter"][0] for m in models],
                }
            )
        m = metrics(records)
        interval = paired_interval(records)
        summary[font] = {
            "overall": m,
            "interval": interval,
            "categories": {
                kind: metrics([r for r in records if r["id"].split("-")[1] == kind])
                for kind in ["drug", "measurement", "lab"]
            },
        }
        summary[font]["passed"] = (
            m["exact"] >= plan["minimumExact"]
            and m["exact"] - m["inter"] >= plan["minimumNetGain"]
            and interval["percentile95Points"][0] > plan["minimumLowerBound"]
            and not m["newClips"]
        )
        print(font, m, interval)
    (ART / "unseen.csv").write_text(out.getvalue())
    (ART / "unseen.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select()
    elif sys.argv[1] == "capture":
        asyncio.run(capture())
    elif sys.argv[1] == "report":
        report()
