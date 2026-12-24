"""Portable, offline review of all new synthetic confirmation comparisons."""

import csv
import json
from html import escape
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from confirm_five import FROZEN, frozen
from crop_reads import PROMPT
from inter_search import ART, ROOT
from release_evidence import STYLE, images

plan, names = frozen()
data = json.loads((ART / "unseen.json").read_text())
labels = {"Inter": "Inter", "V32": "Hippocratic Nova (V32)"}
settings = {
    "chart": "Chart",
    "fax": "Fax",
    "paper": "Paper",
    "mar": "Administration record",
}
files = {
    path.name: path.read_bytes()
    for path in [
        ART / "unseen.csv",
        ART / "unseen.json",
        ART / "round5-plan.json",
        ART / "round5-audit.csv.gz",
    ]
}
files["cases.json"] = FROZEN.read_bytes()
cases = {r["id"]: r for r in json.loads(files["cases.json"])}
groups = {}
with (ART / "unseen.csv").open(newline="") as source:
    for r in csv.DictReader(source):
        groups.setdefault((r["case"], r["setting"]), {})[r["font"]] = r
assert len(groups) == 400
articles = []
for (case, setting), group in groups.items():
    target = cases[case]["text"]
    columns = []
    changed = miss = False
    for font in names:
        row = group[font]
        assert target == row["expected"]
        row.update(
            scene_rgb_sha256=row["scene_sha256"], boxes_xywh=row["boxes"], prompt=PROMPT
        )
        column = images(row, files, ROOT)
        for model in ("0.8B", "2B"):
            output = row[model]
            hit = target == output
            miss |= not hit
            changed |= hit != (group["Inter"][model] == target)
            column += f'<div class="reading {"" if hit else "miss"}"><small>{model}</small><code>{escape(output) or "(empty)"}</code></div>'
        columns.append("<section>" + column + "</section>")
    state = "Different scores" if changed else "Shared miss" if miss else "All exact"
    info = f"<section><small>{settings[setting]} · {cases[case]['field']}</small><h2><code>{escape(target)}</code></h2>{state}</section>"
    articles.append(
        (
            not changed,
            not miss,
            case,
            setting,
            "<article>" + info + "".join(columns) + "</article>",
        )
    )

heads = "".join(f"<b>{labels.get(n, 'Trial ' + n)}</b>" for n in names)
table = ""
for name in names:
    m = data[name]["overall"]
    table += f"<tr><th>{labels.get(name, 'Trial ' + name)}</th><td>{m['exact']}/800</td><td>{m['perModel'][0]}/400</td><td>{m['perModel'][1]}/400</td><td>{m['wins']} / {m['losses']}</td></tr>"
css = (
    "article,header{grid-template-columns:20% repeat("
    + str(len(names))
    + ",minmax(0,1fr))}"
)
css += (
    "@media(max-width:720px){article,header{grid-template-columns:repeat("
    + str(len(names))
    + ",minmax(0,1fr))}body{font-size:14px}th,td{font-size:11px;padding:3px}section{overflow-wrap:anywhere}.reading small{display:block}.reading{padding:5px 2px}code{font-size:12px}}"
)
files[
    "index.html"
] = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Hippocratic · New text comparison</title><style>{STYLE}{css}</style>
<h1>100 new strings in four layouts</h1>
<p>These synthetic examples test typography. The same four templates are used for every string, including lab values in medication layouts. They are not clinical records or instructions. Both Qwen3.5 models saw only the isolated field below each scene. Exact scoring includes case, spacing and punctuation.</p>
<table><thead><tr><th>Design</th><th>Exact</th><th>0.8B</th><th>2B</th><th>Wins / losses</th></tr></thead><tbody>{table}</tbody></table>
<p>Wins and losses compare exact matches against Inter for the same input text, setting and model. Paired disagreements appear first. Shared misses may reflect model behavior. No human reading speed or accuracy was measured.</p>
<p><a href="unseen.csv">Raw readings</a> · <a href="unseen.json">By category</a> · <a href="round5-plan.json">Selection and criteria</a> · <a href="round5-audit.csv.gz">Audit</a></p>
<header><b>Target</b>{heads}</header>{"".join(a[-1] for a in sorted(articles))}</html>""".encode()
with ZipFile(ART / "Hippocratic-100-strings.zip", "w") as archive:
    for path, payload in sorted(files.items()):
        archive.writestr(ZipInfo(path), payload, compress_type=ZIP_DEFLATED)
