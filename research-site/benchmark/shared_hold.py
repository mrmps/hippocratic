"""Sample a second independent synthetic panel before inferencing. No drug instructions."""

import hashlib
import json
import random
from collections import Counter
from pathlib import Path

from shared_panel import norm


def panel():
    rng = random.Random(75493821)
    excluded = set()
    for f in [
        "readings",
        "physicians",
        "library",
        "panel",
        "reconstructions",
        "compact/panel",
        "compact/reconstructions",
        "decimals",
        "../benchmark/shared_panel",
    ]:
        data = json.loads(Path("public", f + ".json").read_text())
        for row in data["trials"] if f == "decimals" else data:
            excluded.update(
                norm(row.get(k)) for k in ("text", "alternative", "misread")
            )
    rows = []
    used = excluded.copy()

    def take(group, setting, count, pool):
        rng.shuffle(pool)
        picked = 0
        for text in pool:
            alt = text.replace(".", "", 1) if "." in text else None
            if norm(text) in used:
                continue
            rows.append(
                {
                    "text": text,
                    "group": group,
                    "setting": setting,
                    "kind": "holdout",
                    "size": (7, 8, 10, 12)[picked % 4],
                    "alternative": alt,
                }
            )
            used.add(norm(text))
            picked += 1
            if picked == count:
                return
        raise ValueError((group, count, picked))

    def fields(lo, hi, places, units):
        return [
            f"{i / 10**places:.{places}f} {u}".strip()
            for i in range(lo, hi)
            if i % 10
            for u in units
        ]

    take("meter", "Meter", 48, fields(101, 200, 2, [""]))
    take("meter", "Meter", 208, fields(201, 2000, 2, [""]))
    take(
        "leading dot",
        "Medication label",
        256,
        ["." + str(i).zfill(3) for i in range(1, 1000) if i % 10],
    )
    take("rate", "Infusion pump", 48, fields(101, 200, 2, ["mL/h"]))
    take("rate", "Infusion pump", 336, fields(1, 5000, 1, ["mL/h"]))
    lab = ["mg/L", "g/dL", "mmol/L", "mg/dL"]
    take("lab", "Lab report", 24, fields(11, 20, 1, lab))
    take("lab", "Lab report", 64, fields(101, 200, 2, lab))
    take("lab", "Lab report", 296, fields(201, 3000, 1, ["mg/dL", "mg/L"]))
    take("quantity", "Medication label", 16, fields(11, 20, 1, ["mg", "mL", "g"]))
    take("quantity", "Medication label", 64, fields(101, 200, 2, ["mg", "mL", "g"]))
    take("quantity", "Medication label", 304, fields(201, 2000, 1, ["mg", "mL"]))
    take(
        "integer control",
        "Chart",
        384,
        [f"{i} {u}" for i in range(1, 801) for u in ["mL", "mg"]],
    )
    rng.shuffle(rows)
    assert len({norm(r["text"]) for r in rows}) == len(rows) == 2048
    assert Counter(r["size"] for r in rows) == {n: 512 for n in (7, 8, 10, 12)}
    assert sum(r["text"].startswith("1.") for r in rows) >= 160
    for i, r in enumerate(rows):
        r["seed"] = 2000000 + i
    return rows


if __name__ == "__main__":
    path = Path("benchmark/shared_hold.json")
    path.write_text(json.dumps(panel(), indent=1) + "\n")
    print(hashlib.sha256(path.read_bytes()).hexdigest())
