"""Produce a masked visual review sheet before mapping the letters to fonts."""

import json
import random
import shutil

import inter_judge as judge
from misreads import OUT, TEMP, candidates, design

judge.CARD = (
    judge.CARD.replace("Il1 O0 8B", "−4.0 +4.0")
    .replace("1.25 mg", "0.61 mg")
    .replace("rn m cl d", "&lt;75.000")
    .replace("IL01-O7B8", "01-2568")
)
judge.OUT = OUT
trial, params = next(iter(candidates("evaluate").items()))
for weight in [400, 700]:
    design(params, weight).save(judge.LAB / f"{trial}-{weight}.woff2")
    shutil.copyfile(
        f"fonts/nova/Nova-{weight}.woff2", judge.LAB / f"Nova-{weight}.woff2"
    )
order = ["Inter", trial, "Nova"]
random.SystemRandom().shuffle(order)
mapping = dict(zip("ABC", order))
hashes = judge.render("blind", mapping)
(TEMP / "key.json").write_text(json.dumps({"mapping": mapping, "hashes": hashes}))
