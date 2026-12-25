"""Test the context-specific design on a second disjoint panel."""

import hashlib
import json
import re
import shutil
from functools import cache
from pathlib import Path

import incident
from decimal_final import out
from decimal_search import IM, ROOT, SIZES, cached, e

CONFIRM = "631800310a71bfdcc831187a8c1da71bedca1a29bc84efda290ffe462430c204"
VALIDATE = "b503e4c74d9c2125fe2ecfa1f7c94630439c50493ea6f19e29dd551415e1b4b7"


@cache
def face(font, w):
    if isinstance(font, int):
        from decimal_pair import simulator

        return simulator(w, font)
    return cached(font, w)


def run(validate=False):
    kind = "validate" if validate else "confirm"
    design = "inset" if validate else "pair"
    cache_dir = ROOT / kind
    assert e.TRIAL == "compact"
    cache_dir.mkdir(exist_ok=True, parents=True)
    hold = Path(
        "benchmark/decimal_validation.json"
        if validate
        else "benchmark/decimal_confirmation.json"
    )
    assert hashlib.sha256(hold.read_bytes()).hexdigest() == (
        VALIDATE if validate else CONFIRM
    )
    rows = []

    def render(i, t, font, views):
        if isinstance(font, int):
            t = re.sub(r"1(?=\.)", "\ue001", t)
        return e.render(
            (i, {"text": t}, font), views=views, get_face=face, inputs=IM, ocr=False
        )

    for i, r in enumerate(e.read(hold), 70000 if validate else 50000):
        group = [dict(r, kind=kind, size=s, seed=i) for s, _, _ in SIZES]
        for f in ["hippocratic", "inter", "arial"]:
            crops = render(i, r["text"], f, SIZES)
            for row, (key, _) in zip(group, crops, strict=True):
                row["compact" if f == "hippocratic" else f] = {"crop": key}
        rows.extend(group)

    def read_models(pending):
        keys = [d["crop"] for d in pending]
        for m in e.MODELS:
            e.transcribe(m, keys, cache_dir, IM)
            answers = dict(
                map(json.loads, (cache_dir / (m + ".jsonl")).read_text().splitlines())
            )
            for d in pending:
                d[m] = answers[d["crop"]]

    read_models([r[f] for r in rows for f in ["compact", "inter", "arial"]])
    from decimal_pair import build_pair

    data = e.read(Path("public/decimals.json"))
    inset = 0
    if validate:
        data["insetRanking"] = e.read(ROOT / "inset.json")["ranking"]
        inset = data["insetRanking"][0][-1]
    others = [r for r in data["trials"] if r["kind"] != kind]
    rows.extend(r for r in others if r["kind"] not in ["confirm", "validate"])
    pending = []
    for r in rows:
        if "1." not in r["text"]:
            r[design] = r["compact"]
        else:
            if r["kind"] == "repeat":
                views = [SIZES[-1]]
            elif r["kind"] == "legacy":
                views = incident.SETTINGS
            else:
                views = SIZES
            j = next(j for j, v in enumerate(views) if v[0] == r["size"])
            key = render(r["seed"], r["text"], inset, views)[j][0]
            r[design] = {"crop": key}
            pending.append(r[design])
    read_models(pending)
    for r in rows:
        for f in ("compact", "inter", "arial", design):
            path = IM / (r[f]["crop"] + ".png")
            shutil.copy(path, out)
    for w in (400, 700):
        (out / f"{design}-{w}.ttf").write_bytes(build_pair(w, inset))
    data["trials"] = rows + [r for r in others if r["kind"] in ["confirm", "validate"]]
    Path("public/decimals.json").write_text(json.dumps(data, indent=1))


if __name__ == "__main__":
    run()
