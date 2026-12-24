"""Evaluate a frozen design on withheld fields, new offsets and prior incidents."""

import hashlib
import json
import shutil
from pathlib import Path

import incident
from decimal_search import FRESH, IM, ROOT, SIZES, cached, e, label
from decimal_shape import AXES, build

out = Path("public/decimal")


def run():
    assert e.TRIAL == "compact"
    out.mkdir(exist_ok=True)
    rankings = [e.read(ROOT / f"dev{i}.json")["ranking"] for i in range(2)]
    p = tuple(rankings[-1][0]["p"])
    lock = ROOT / "lock.json"
    if not lock.exists():
        lock.write_text(json.dumps(p))
    assert tuple(e.read(lock)) == p
    hold = Path("benchmark/decimal_holdout.json")
    assert hashlib.sha256(hold.read_bytes()).hexdigest() == FRESH
    rows = []
    pending = []
    previous = e.read(Path("public/reads.json"))

    def add(i, kind, case, views):
        group = [
            {
                "kind": kind,
                "text": case["text"],
                "group": case.get("group", kind),
                "alternative": case.get("alternative", case.get("misread")),
                "size": size,
                "seed": i,
                "source": case.get("source"),
            }
            for size, _, _ in views
        ]
        for name, font in [
            ("candidate", p),
            ("compact", "hippocratic"),
            ("inter", "inter"),
            ("arial", "arial"),
        ]:
            images = e.render(
                (i, case, font), views=views, get_face=cached, inputs=IM, ocr=False
            )
            for j, (key, _) in enumerate(images):
                data = {"key": key}
                if kind == "legacy" and name != "candidate":
                    old = previous[case["id"]]["views"][j][font]
                    assert old["image"] == key + ".png"
                    data.update({m: old[m] for m in e.MODELS})
                else:
                    pending.append(data)
                group[j][name] = data
        rows.extend(group)

    for i, case in enumerate(e.read(hold)):
        add(30000 + i, "fresh", case, SIZES)
    for j, (t, a, size) in enumerate(
        [("1.8", "18", 2), (".1", "1", 1), ("0.6 mg", "0.8 mg", 2)]
    ):
        for i in range(32):
            add(
                40000 + j * 100 + i,
                "repeat",
                {"text": t, "alternative": a},
                [SIZES[size]],
            )
    for i, r, s in incident.cases():
        if s in ("development", "held-out"):
            add(i, "legacy", r, incident.SETTINGS)
    known = {
        data["key"]: data
        for row in rows
        if row["kind"] == "legacy"
        for data in [row["compact"], row["inter"], row["arial"]]
    }
    for d in pending:
        if d["key"] in known:
            d.update(known[d["key"]])
    label([d for d in pending if "small" not in d])
    gap = e.read(ROOT / "gap.json")
    fixed = e.read(ROOT / "fixed.json")
    for key in {
        v["key"] for row in rows for v in row.values() if isinstance(v, dict)
    } | {r["key"] for r in gap + fixed}:
        shutil.copy(IM / (key + ".png"), out)
    for entry in (
        gap
        + fixed
        + [r[f] for r in rows for f in ("compact", "inter", "arial", "candidate")]
    ):
        entry["crop"] = entry.pop("key")
    for w in (400, 700):
        (out / f"{w}.ttf").write_bytes(build(p, w))
    shutil.copy("public/compact/OFL.txt", out)
    Path("public/decimals.json").write_text(
        json.dumps(
            {
                "fixed": fixed,
                "gap": gap,
                "trials": rows,
                "winner": p,
                "axes": (AXES + ("one_right",))[: len(p)],
                "rankings": rankings,
                "proxyCount": e.read(ROOT / "proxy.json")["count"],
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    run()
