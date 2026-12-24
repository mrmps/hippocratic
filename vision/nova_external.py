"""Run the locked Nova and Inter on the existing independent drug-name challenge."""

import asyncio
import csv
import json
import sys
from pathlib import Path

from fresh import fresh_cases
from inter_search import ROOT, SCENES, metrics, paired_interval, read, rows

REPORT = Path("vision/nova-results.json")


async def capture():
    import clinical_capture as cap

    cases = [c for c in fresh_cases() if not c["text"].startswith(("↑", "↓"))]
    cap.SITE, cap.DEST = ROOT, SCENES
    css = Path("dist/room/faces.css").read_text().replace("url(", "url(../room/")
    for w in (400, 700):
        css += f"@font-face{{font-family:Nova;font-weight:{w};src:url(../../fonts/nova/Nova-{w}.woff2)}}"
    (ROOT / "faces.css").write_text(css)
    # Render every font in precisely the same grid position, with identical neighboring cells.
    jobs = list(cap.jobs(cases))
    batches = []
    for start in range(0, len(jobs), 16):
        for name in ("Inter", "Nova"):
            batches.append(
                [
                    dict(r, font=name) if r["font"] == "Inter" else r
                    for r in jobs[start : start + 16]
                ]
            )
    cap.FONTS.append("Nova")
    queue = iter(batches)
    async with cap.async_playwright() as pw:
        browser = await pw.chromium.launch()
        with (ROOT / "external.jsonl").open("w") as out:
            await asyncio.gather(
                *(cap.worker(browser, cases, queue, out) for _ in range(8))
            )
        await browser.close()
    selected = [r for r in rows("external") if r["font"] in ("Inter", "Nova")]
    (ROOT / "external.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in selected)
    )
    print(len(selected), "captures", flush=True)


def report():
    models = [
        json.loads((ROOT / f"external-{m}.json").read_text()) for m in ["08b", "2b"]
    ]
    index = {(r["id"], r["p"], r["font"]): r for r in rows("external")}
    records = []
    with open("artifacts/interlab/medications.csv", "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "id",
                "setting",
                "expected",
                "Inter 0.8B",
                "Inter 2B",
                "Nova 0.8B",
                "Nova 2B",
                "Inter hash",
                "Nova hash",
            ]
        )
        for i, p, font in sorted(index):
            if font != "Nova":
                continue
            a, b = (index[i, p, f] for f in ("Inter", "Nova"))
            assert a["expected"] == b["expected"]
            left, right = (
                [m[f"{i}~{p}~{f}"][0] for m in models] for f in ("Inter", "Nova")
            )
            writer.writerow([i, p, a["expected"], *left, *right, a["key"], b["key"]])
            records.append(
                {
                    "id": i,
                    "target": a["expected"],
                    "place": p,
                    "outputs": right,
                    "base": left,
                    "newClip": b.get("clipped", False) and not a.get("clipped"),
                    "split": "held",
                }
            )
    # Adjacent name pairs share labels with the single-name placements.
    for r in records:
        r["id"] = str(int(r["id"].split("-")[1]) // 2)
    summary = {
        "drugNames": len({v for r in records for v in r["target"].split(" | ")}),
        "overall": metrics(records),
        "pairedByAdjacentNames": paired_interval(records),
        "bySetting": {
            p: metrics([r for r in records if r["place"] == p])
            for p in sorted({r["place"] for r in records})
        },
    }
    data = json.loads(REPORT.read_text())
    data["externalMedications"] = summary
    REPORT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(summary)


if __name__ == "__main__":
    if sys.argv[1] == "capture":
        asyncio.run(capture())
    elif sys.argv[1] == "read":
        read("external")
    elif sys.argv[1] == "report":
        report()
