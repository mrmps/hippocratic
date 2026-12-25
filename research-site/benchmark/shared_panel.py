"""Deterministic synthetic field sampling. No clinical recommendations."""

import json
import random
import re
from pathlib import Path


def norm(s):
    return re.sub(r"\s+", "", s or "").casefold()


def panel():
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
    ]:
        data = json.loads(Path("public", f + ".json").read_text())
        for x in data["trials"] if f == "decimals" else data:
            excluded.update(norm(x.get(k)) for k in ["text", "misread", "alternative"])
    rng = random.Random(981271)
    fresh = []
    # A mix of meter values, leading-dot stress strings, rates, quantities and integer controls.
    groups = [
        ("meter", "Meter", 256, [(f"{i / 10:.1f}") for i in range(10, 401)]),
        (
            "leading dot",
            "Medication label",
            256,
            ["." + str(i).zfill(3) for i in range(1, 1000) if i % 10],
        ),
        (
            "rate",
            "Infusion pump",
            384,
            [f"{i / 10:.1f} mL/h" for i in range(1, 5000) if i % 10],
        ),
        (
            "lab",
            "Lab report",
            384,
            [
                f"{i / 100:.2f} " + u
                for i in range(10, 3000)
                if i % 10
                for u in ["mmol/L", "mg/dL"]
            ],
        ),
        (
            "quantity",
            "Medication label",
            384,
            [
                f"{i / 100:.2f} " + u
                for i in range(1, 2000)
                if i % 10
                for u in ["mL", "mg"]
            ],
        ),
        (
            "integer control",
            "Chart",
            384,
            [f"{i} " + u for i in range(1, 701) for u in ["mg", "mL"]],
        ),
    ]
    for group, setting, n, strings in groups:
        pool = [s for s in strings if norm(s) not in excluded]
        targeted = [s for s in pool if "1." in s]
        other = [s for s in pool if "1." not in s]
        k = min(n // 2, len(targeted))
        chosen = rng.sample(targeted, k) + rng.sample(other, n - k)
        rng.shuffle(chosen)
        for i, s in enumerate(chosen):
            fresh.append(
                {
                    "text": s,
                    "group": group,
                    "setting": setting,
                    "kind": "fresh",
                    "size": [7, 8, 10, 12][i % 4],
                    "alternative": s.replace(".", "", 1) if "." in s else None,
                }
            )
    rng.shuffle(fresh)
    assert len({norm(r["text"]) for r in fresh}) == len(fresh) == 2048
    for i, r in enumerate(fresh):
        r["seed"] = 1000000 + i
    return fresh


if __name__ == "__main__":
    Path("benchmark/shared_panel.json").write_text(json.dumps(panel(), indent=1) + "\n")
