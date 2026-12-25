"""Reproduce every crop, match the corresponding model output, and audit all losses."""

import base64
import csv
import hashlib
import io
import json
import re
import shutil
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import shared_lead
import shared_precision
from PIL import Image
from shared_climb import build
from shared_holdout import confirmation, params
from shared_run import FONTS, IM, ROOT, e, fields, render, row

MODELS = ["small", "large"]


def read_outputs(prefix=""):
    answers = {}
    for m in MODELS:
        items = list(
            map(json.loads, (ROOT / (prefix + m + ".jsonl")).read_text().splitlines())
        )
        answers[m] = dict(items)
        assert len(items) == len(answers[m])
    return answers


def classify(t, x, alt):
    if x == alt:
        return "listed alternative"
    if not x:
        return "empty"
    if (
        len(x) > len(t) + 12
        or any(c in x for c in "<>\n")
        or (re.search("[0-9]", t) and not re.search("[0-9]", x))
    ):
        return "flagged output"
    if t.replace(" ", "") == x.replace(" ", ""):
        return "spacing"
    if t.lower() == x.lower():
        return "case"
    if t.replace(".", "") == x and "." in t:
        return "decimal lost"
    if "".join(re.findall(r"[0-9.]", t)) != "".join(re.findall(r"[0-9.]", x)):
        return "number or punctuation"
    return "unit or other text"


def audit(rows, answers):
    losses = []
    for r in rows:
        for m in MODELS:
            k = r["crops"]["compact"]
            if answers[m][k] != r["text"]:
                continue
            for f, crop in r["crops"].items():
                got = answers[m][crop]
                if got == r["text"]:
                    continue
                assert k != crop
                losses.append(
                    {
                        "seed": r["seed"],
                        "kind": r["kind"],
                        "size": r["size"],
                        "group": r["group"],
                        "font": f,
                        "model": m,
                        "truth": r["text"],
                        "output": got,
                        "reason": classify(r["text"], got, r["alternative"]),
                        "compactCrop": k,
                        "otherCrop": crop,
                    }
                )
    return losses


def verify(r):
    expected = row(r)["crops"]
    expected["challenger"] = render(r, tuple(e.read(ROOT / "locked.json")[0]["p"]))
    q = tuple(e.read(ROOT / "single.json")[0]["p"])
    expected["precision"] = (
        render(r, q)
        if shared_precision.encode(r["text"], q) != r["text"]
        else expected["compact"]
    )
    p = params("lead-lock")
    expected["lead"] = (
        render(r, p)
        if shared_lead.encode(r["text"], p) != r["text"]
        else expected["compact"]
    )
    assert expected == r["crops"], r["seed"]


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def publish(rows, answers, losses):
    second = read_outputs("recheck-")
    for d in losses:
        m = d["model"]
        a, b = (second[m][d[z]] for z in ["compactCrop", "otherCrop"])
        d.update(
            compactReplay=a,
            otherReplay=b,
            lossReproduced=int(a == d["truth"] and b != d["truth"]),
            bothIdentical=int(a == d["truth"] and b == d["output"]),
        )
    with open("public/regressions.csv", "w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(losses[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: safe(v) for k, v in item.items()} for item in losses)
    images = {}
    for r in rows:
        results = {}
        for f, crop in r.pop("crops").items():
            if crop not in images:
                raw = (IM / (crop + ".png")).read_bytes()
                im = Image.open(io.BytesIO(raw))
                assert (
                    hashlib.sha256(im.tobytes() + str(im.size).encode()).hexdigest()[
                        :24
                    ]
                    == crop
                )
                images[crop] = "data:image/png;base64," + base64.b64encode(raw).decode()
            results[f] = {"crop": crop, **{m: answers[m][crop] for m in MODELS}}
        r["results"] = results
    locked = e.read(ROOT / "locked.json")
    single = e.read(ROOT / "single.json")
    fonts = [
        {"id": f, "label": FONTS[f][0], "url": FONTS[f][1]}
        for f in [
            "compact",
            "challenger",
            "precision",
            "lead",
            "inter",
            "arial",
            "decimal",
            "pair",
            "inset",
            "contour",
            "research",
        ]
    ]
    folder = Path("public/focus")
    folder.mkdir(exist_ok=True)
    for w in (400, 700):
        (folder / f"lead-{w}.ttf").write_bytes(
            shared_lead.build(params("lead-lock"), w)
        )
        (folder / f"precision-{w}.ttf").write_bytes(
            shared_precision.build(tuple(single[0]["p"]), w)
        )
        (folder / f"{w}.ttf").write_bytes(build(tuple(locked[0]["p"]), w))
    shutil.copy("public/compact/OFL.txt", folder)
    rows.sort(
        key=lambda r: (
            r["kind"] == "fresh",
            -sum(
                r["results"]["compact"][m] == r["text"] != r["results"]["challenger"][m]
                for m in MODELS
            ),
            r["text"] != "1.8",
        )
    )
    Path("public/shared.json").write_text(
        json.dumps(
            {
                "fonts": fonts,
                "rows": rows,
                "images": images,
                "replayed": {
                    f"{d['seed']}/{d['font']}/{d['model']}": bool(d["lossReproduced"])
                    for d in losses
                },
                "development": locked,
                "precisionDevelopment": single,
                "leadDevelopment": e.read(ROOT / "lead-lock.json"),
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )
    )
    print(
        "Images",
        len(images),
        "losses",
        len(losses),
        "repeated",
        sum(x["lossReproduced"] for x in losses),
    )
    for f in FONTS:
        for kind in ["fresh", "holdout", "prior"]:
            panel = [r for r in rows if r["kind"] == kind]
            hits = [sum(r["results"][f][m] == r["text"] for r in panel) for m in MODELS]
            wins = sum(
                r["results"][f][m] == r["text"] != r["results"]["compact"][m]
                for m in MODELS
                for r in panel
            )
            drops = [d for d in losses if d["font"] == f and d["kind"] == kind]
            print(
                f,
                kind,
                hits,
                wins,
                len(drops),
                sum(d["lossReproduced"] for d in drops),
                dict(Counter(d["reason"] for d in drops)),
            )


if __name__ == "__main__":
    assert e.TRIAL == "compact"
    rows = e.read(ROOT / "both.json")
    assert fields() + confirmation() == [
        {k: v for k, v in r.items() if k != "crops"} for r in rows
    ]
    answers = read_outputs()
    losses = audit(rows, answers)
    if sys.argv[1] == "recheck":
        with ProcessPoolExecutor(12) as pool:
            list(pool.map(verify, rows, chunksize=20))
        print(len(losses))
        (ROOT / "recheck.json").write_text(
            json.dumps(
                [
                    {"crops": {k: d[k] for k in ["compactCrop", "otherCrop"]}}
                    for d in losses
                ]
            )
        )
    else:
        publish(rows, answers, losses)
