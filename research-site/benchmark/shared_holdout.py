"""After locking Lead, render the full paired comparison for both panels."""

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import shared_lead
import shared_precision
from shared_run import ROOT, e, render, row


def confirmation():
    path = Path("benchmark/shared_hold.json")
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "ee91379c002e95e1521576c328ccc4371a8149e1d56556d3e0b6740941be7a9f"
    )
    return e.read(path)


@cache
def params(name):
    return tuple(e.read(ROOT / (name + ".json"))[0]["p"])


def complete(r):
    if "crops" not in r:
        r = row(r)
        r["crops"]["challenger"] = (
            render(r, params("locked")) if "1." in r["text"] else r["crops"]["compact"]
        )
        q = params("single")
        r["crops"]["precision"] = (
            render(r, q)
            if shared_precision.encode(r["text"], q) != r["text"]
            else r["crops"]["compact"]
        )
    p = params("lead-lock")
    r["crops"]["lead"] = (
        render(r, p)
        if shared_lead.encode(r["text"], p) != r["text"]
        else r["crops"]["compact"]
    )
    return r


if __name__ == "__main__":
    original = e.read(ROOT / "additional.json")
    assert all(r["text"].count("1.") <= 1 for r in original + confirmation())
    with ProcessPoolExecutor(14) as workers:
        data = list(workers.map(complete, original + confirmation(), chunksize=32))
    (ROOT / "both.json").write_text(json.dumps(data))
