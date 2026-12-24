"""Rebuild the isolated field comparison using the frozen Compact renderer."""

import json
import shutil
from functools import lru_cache
from pathlib import Path

import evaluate as e
from PIL import ImageFont

DEV = {
    "line-break",
    "calibrator",
    "dose",
    "vfend",
    "phenytoin",
    "concentration",
    "heparin",
    "carton",
    "oxygen",
    "target",
    "alert",
    "low",
}
HELD = {
    "corridor",
    "ketamine",
    "trental",
    "glucose",
    "codeine",
    "syringe-scale",
    "wraparound",
    "mass",
    "elixir",
}
VIEWS = ["16px", "12px", "11px bold", "10px", "8px stress", "7px stress"]
SETTINGS = e.VIEWS + [(8, 0.85, 400), (7, 0.95, 400)]
CACHE = Path(".cache/incident")
OUT = Path("public/reads")
CLIMB = Path(".cache/climb")


@lru_cache(None)
def face(name, w):
    if name in e.FONTS:
        return e.face(name, w)
    if name == "fallback":
        weight = 3 if w == 400 else 6
        path = next(Path("/System/Library/Fonts").glob(f"*ック W{weight}.ttc"))
        return ImageFont.truetype(str(path), 64), set(
            e.TTFont(path, fontNumber=0).getBestCmap()
        )
    path = CLIMB / ("" if name == "r1" else name.removeprefix("r")) / f"{w}.ttf"
    return ImageFont.truetype(str(path), 64), set(e.TTFont(path).getBestCmap())


def cases():
    for i, r in enumerate(e.read(Path("public/readings.json"))):
        k = r["id"]
        if r["systemFont"] or k in ("sachet", "white-cells"):
            yield i, r, "fallback"
            continue
        split = "development" if k in DEV else "held-out" if k in HELD else "context"
        assert (split != "context") == (r["category"] == "Reported pair")
        yield i, r, split


def measure(names, development=False):
    output = CACHE / "search" if development else OUT
    output.mkdir(exist_ok=True)
    jobs = {}
    for i, r, split in cases():
        if development and split != "development":
            continue
        fonts = {"fallback": "fallback"} if split == "fallback" else names
        views = [{"label": label} for label in VIEWS]
        for alias, name in fonts.items():
            rendered = e.render(
                (i, r, name), views=SETTINGS, get_face=face, inputs=output, ocr=False
            )
            for view, (key, _) in zip(views, rendered, strict=True):
                view[alias] = {"image": key + ".png"}
        jobs[r["id"]] = {"split": split, "views": views}
    crops = [
        field
        for job in jobs.values()
        for v in job["views"]
        for n, field in v.items()
        if n != "label"
    ]
    label_crops(crops, output)
    return jobs


def label_crops(crops, output):
    keys = [x["image"][:-4] for x in crops]
    for m in e.MODELS:
        e.transcribe(m, keys, CACHE, output)
        answers = dict(
            map(json.loads, (CACHE / (m + ".jsonl")).read_text().splitlines())
        )
        for key, crop in zip(keys, crops, strict=True):
            crop[m] = answers[key]


def select():
    options = {"hippocratic": []}
    search = {}
    for prefix, stem in [("r", "search"), ("s", "stress")]:
        data = e.read(CLIMB / (stem + ".json"))
        assert set(data["development"]) == DEV
        search[prefix] = {
            "axes": data["axes"],
            "evaluations": len(data["runs"]),
            "vectors": sum(r["phase"] == 0 for r in data["runs"]),
        }
        for i, p in enumerate(data["choices"], 1):
            options[prefix + str(i)] = p
    jobs = measure({n: n for n in options}, True)
    ranks = []
    for n, p in options.items():
        scores = {}
        for reader in e.MODELS:
            standard = stress = swaps = 0
            for _, r, split in cases():
                if split != "development":
                    continue
                for j, v in enumerate(jobs[r["id"]]["views"]):
                    got = v[n][reader]
                    swaps += got == r["misread"]
                    if j < 4:
                        standard += got != r["text"]
                    else:
                        stress += got != r["text"]
            scores[reader] = {
                "standardErrors": standard,
                "stressErrors": stress,
                "alternativeMatches": swaps,
                "loss": standard * 4 + stress + swaps * 3,
            }
        loss = sum(x["loss"] for x in scores.values())
        ranks.append(
            dict(
                name=n,
                loss=loss,
                peak=max(x["loss"] for x in scores.values()),
                distance=sum(x * x for x in p),
                axes=p,
                **scores,
            )
        )
    ranks.sort(key=lambda x: (x["loss"], x["peak"], x["distance"], x["name"]))
    winner = next(x["name"] for x in ranks if x["name"] != "hippocratic")
    result = {
        "candidate": winner,
        "search": search,
        "development": sorted(DEV),
        "heldOut": sorted(HELD),
        "ranking": ranks,
    }
    Path("public/selection.json").write_text(json.dumps(result, indent=2) + "\n")
    print(winner, ranks[:2], flush=True)
    return winner


def repeat_matches(results, winner):
    """Resample noise and subpixel position only where a full alternative appeared."""
    repeats = []
    for i, r, split in cases():
        if split == "fallback":
            continue
        for j, view in enumerate(results[r["id"]]["views"]):
            names = {**{n: n for n in e.FONTS}, "candidate": winner}
            if not any(view[n][m] == r["misread"] for n in names for m in e.MODELS):
                continue
            for phase in range(1, 13):
                fields = {}
                for alias, n in names.items():
                    key, _ = e.render(
                        (i + phase * 1000, r, n),
                        views=[SETTINGS[j]],
                        get_face=face,
                        inputs=OUT,
                        ocr=False,
                    )[0]
                    fields[alias] = {"image": key + ".png"}
                repeats.append(
                    {"id": r["id"], "view": j, "phase": phase, "fields": fields}
                )
    fields = [field for x in repeats for field in x["fields"].values()]
    label_crops(fields, OUT)
    Path("public/repeats.json").write_text(
        json.dumps(repeats, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    assert e.TRIAL == "compact", "Run with TRIAL=compact"
    CACHE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True)
    winner = select()
    preview = Path("public/contour")
    preview.mkdir(exist_ok=True)
    shutil.copyfile(e.P / "OFL.txt", preview / "OFL.txt")
    for w in (400, 700):
        shutil.copyfile(face(winner, w)[0].path, preview / f"{w}.ttf")
    results = measure({**{n: n for n in e.FONTS}, "candidate": winner})
    Path("public/reads.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    )

    repeat_matches(results, winner)
