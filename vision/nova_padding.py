"""Sensitivity check only. Never select a variant with these results."""

import csv
import json
import sys

from inter_search import ART, HELD, ROOT, TARGETS, WEB, metrics


def samples():
    data = json.loads((WEB / "crops.json").read_text())
    for key, hash_value in sorted(data["hashes"].items()):
        i, _p, f = key.split("~")
        if i in HELD and f in ("Inter", "Nova"):
            yield (
                key,
                hash_value,
                [[x, y + 2, w, h - 4] for x, y, w, h in data["boxes"][key]],
            )


def run():
    import crop_reads as cr

    crops, tasks, _ = cr.prepare(samples())
    size = "2b" if "--2b" in sys.argv else "08b"
    path = cr.CACHE / (size + ".jsonl")
    cr.infer(crops, path)
    lookup = cr.reads(path)
    results = {}
    for key, tokens in tasks.items():
        sep = " " if key.startswith("maude-772389~meter~") else " | "
        results[key] = sep.join(lookup[t] for t in tokens)
    (ROOT / f"padding-{size}.json").write_text(json.dumps(results))


def report():
    outputs = [
        json.loads((ROOT / f"padding-{size}.json").read_text())
        for size in ["08b", "2b"]
    ]
    data = json.loads((WEB / "crops.json").read_text())
    changed = {"Nova": 0, "Inter": 0}
    records = []
    with (ART / "padding.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "case",
                "setting",
                "target",
                "font",
                "model",
                "original",
                "tight",
                "scene",
                "tight_xywh",
            ]
        )
        for (i, p), t in sorted(TARGETS.items()):
            if i not in HELD:
                continue
            item = {"id": i, "target": t, "newClip": False}
            for font, field in [("Inter", "base"), ("Nova", "outputs")]:
                key = f"{i}~{p}~{font}"
                item[field] = [m[key] for m in outputs]
                for j, v in enumerate(item[field]):
                    orig = data["rows"][key][j]
                    changed[font] += int((orig == t) != (v == t))
                    writer.writerow(
                        [
                            i,
                            p,
                            t,
                            font,
                            ["0.8B", "2B"][j],
                            orig,
                            v,
                            data["hashes"][key],
                            json.dumps(
                                [
                                    [x, y + 2, w, h - 4]
                                    for x, y, w, h in data["boxes"][key]
                                ]
                            ),
                        ]
                    )
            records.append(item)
    assert len(records) == 142
    rpt = ART / "padding.json"
    rpt.write_text(
        json.dumps({"scores": metrics(records), "changedVerdicts": changed}, indent=2)
        + "\n"
    )
    print(rpt.read_text())


if __name__ == "__main__":
    if "--report" in sys.argv:
        report()
    else:
        run()
