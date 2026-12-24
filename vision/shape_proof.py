"""Build the offline comparison with .venv/bin/python vision/shape_proof.py."""

import json
from base64 import b64encode
from collections import defaultdict
from html import escape
from pathlib import Path

from PIL import Image
from shape_eval import fonts
from shape_layout import render
from shape_search import FOLDER, LABEL

ROOT = Path(__file__).resolve().parents[1]

OUT = ROOT / "artifacts" / FOLDER
FONTS = ["Inter", "D01", "Control", LABEL, "Arial"]
ANCHORS = {128: "Lens", 129: "Printout", 130: "Troponin"}
CONDITIONS = [
    (16, 0.15, 400, 1),
    (12, 0.55, 400, 4),
    (10, 0.8, 700, 7),
    (9, 1.05, 400, 11),
]

REPORTS = {
    row["id"]: row for row in json.loads((ROOT / "vision/misreads.json").read_text())
}
HEADER = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Digit comparison</title>
<style>
*{box-sizing:border-box}
body{margin:auto;max-width:970px;padding:24px 16px;background:#f7f8fa;color:#182534;
font:14px/1.5 system-ui;font-variant-numeric:tabular-nums}
h1{letter-spacing:-.04em;margin:0;font-size:32px}
p{color:#495766;margin:8px 0 16px;max-width:83ch}
table{width:100%;border-collapse:collapse;background:white}
td,th{padding:6px;text-align:right}th:first-child{text-align:left}
tr+tr{border-top:1px solid #edf0f4}
.g{background:#e2f6f1;color:#00544b}
nav{position:sticky;top:0;background:#f7f8fa;padding:12px 0 0;z-index:1}
select{color:inherit;background:white;border:1px solid #bac5cd;border-radius:6px;padding:7px;font:inherit}
output{float:right;line-height:36px}
article{margin:12px 0 20px;background:white;border-radius:9px;overflow:hidden}
header{background:#e7ecf1;padding:9px 12px;display:flex;align-items:center;gap:5px 18px;flex-wrap:wrap}
header span{color:#445363;font-size:13px}
strong,code{font:600 16px ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.row{display:grid;align-items:center;grid-template-columns:1fr 3fr 1.5fr 1fr 1fr 2fr;
gap:6px;padding:5px 12px;text-align:right}
.row>:first-child{text-align:left}
.row>*{min-width:0}
img{width:220px;max-width:100%;justify-self:center}
.row+.row{border-top:1px solid #e7ecf1}
.head{margin-top:10px;background:#263746;color:white;font-weight:500}
em{font-style:normal;color:#a42d0d;font-weight:650}
small{display:block;font-size:12px}
@media(max-width:720px){
body{padding:12px 6px;font-size:12px}
.row{grid-template-columns:1fr 1.4fr 1fr 1fr 1.7fr;padding:6px;gap:3px}
img{grid-column:1/-1;grid-row:1}
.head span{display:none}
td,th{padding:5px 2px}
code,small{font-size:11px}
select{max-width:42%;padding:5px}
output{line-height:29px}
}
</style>
<h1>Digit comparison · G01</h1>
<p>G01 is experimental. D01 is the previous spacing trial. Control keeps G01’s font metrics and restores the original digit contours.
These machine readings cannot predict physician errors. Qwen ran on 12 px synthetic fields and all three reconstructed cases for Inter, Control and G01.</p>
"""

CONTROLS = """
<p>Counts above cover the 128 fresh synthetic pairs only. The three reconstructed incidents appear first below. OCR compares the raw transcription with the target,
treating − and - as equivalent. CNN and Qwen scores show support for the target over the alternative.
Scores above 50% count as matches. Qwen averages target-first (AB) and target-second (BA) scores.
A flip means swapping the choices changed the decision. Wins and losses include any reader, so mixed sets appear in both. A dash means no reading. ∅ marks empty OCR.</p>
<nav>
<output aria-live="polite"></output>
<select aria-label="Case group" id="group">
<option value="">All cases</option><option value="anchor">Physician cases</option>
<option value="fraction">Fraction size</option><option value="synthetic">Synthetic pairs</option></select>
<select aria-label="Show comparisons with" id="issue">
<option value="">All readings</option><option value="gain">Trial wins vs Inter</option><option value="loss">Trial losses vs Inter</option>
<option value="empty">OCR blank</option><option value="ocr">OCR mismatch</option>
<option value="cnn">CNN ≤ 50%</option><option value="qwen">Qwen ≤ 50%</option>
<option value="flip">Order flip</option></select>
<div class="row head"><b>Font</b><span style="text-align:center">Crop</span><b>OCR</b>
<b>CNN</b><b>Qwen</b><b>AB / BA</b></div></nav>
"""

FOOTER = """
<script>
const group = document.querySelector('#group'), issue = document.querySelector('#issue');
const cases = document.querySelectorAll('article');
function filter() {
  let count = 0;
  for (const item of cases) {
    item.hidden = (group.value && !item.classList.contains(group.value)) ||
                  (issue.value && !item.classList.contains(issue.value)) || false;
    if (!item.hidden) count++;
  }
  document.querySelector('output').textContent = count + ' sets';
}
group.onchange = issue.onchange = filter;
filter();
</script></html>
"""


def mismatch(row):
    return row["ocr"].replace("−", "-") != row["text"].replace("−", "-")


def flip(q):
    return (q["ab"] > 0.5) != (q["ba"] > 0.5)


def summary(rows):
    yield """<table><thead><tr><th>Font</th><th>OCR matches</th><th>CNN matches</th>
             <th>Qwen matches</th><th>Flips</th></tr></thead><tbody>"""
    for font in FONTS:
        samples = [r for r in rows if r["font"] == font]
        qs = [r["qwen"] for r in samples if r["qwen"]]
        n = len(samples)
        ocr = n - sum(map(mismatch, samples))
        cnn = sum(r["cnn"] > 0.5 for r in samples)
        qwen = sum(q["p_a"] > 0.5 for q in qs)
        style = ' class="g"' if font == LABEL else ""
        yield (
            f"<tr{style}><th>{font}</th><td>{ocr}/{n}</td><td>{cnn}/{n}</td>"
            f"<td>{f'{qwen}/{len(qs)}' if qs else '—'}</td>"
            f"<td>{sum(map(flip, qs)) if qs else '—'}</td></tr>"
        )
    yield "</tbody></table>"


def support(value):
    label = f"{value:.1%}"
    if label == "50.0%" and value != 0.5:
        return ">50%" if value > 0.5 else "&lt;50%"
    return label


def comparison(key, samples, full):
    i, condition, reverse = key
    px, blur, weight, noise = CONDITIONS[condition]
    first = samples[0]
    target, alt = escape(first["text"]), escape(first["alternative"])
    name = (
        f"Physician case · {ANCHORS[i]}" if i in ANCHORS else f"Synthetic pair {i + 1}"
    )
    flags = {"anchor" if i in ANCHORS else "synthetic"}
    if reverse:
        name += " · Synthetic reversal"
    if i in ANCHORS:
        case = REPORTS[ANCHORS[i].lower()]
        name = f'<a href="{escape(case["source"])}">{name}</a>'
    layout = " · 65% fraction" if first["reduced"] else ""
    baseline, trial = [
        next(r for r in samples if r["font"] == f) for f in ["Inter", LABEL]
    ]

    def correct(r):
        return [not mismatch(r), r["cnn"] > 0.5] + (
            [r["qwen"]["p_a"] > 0.5] if r["qwen"] else []
        )

    for old, new in zip(correct(baseline), correct(trial), strict=True):
        if old != new:
            flags.add("gain" if new else "loss")
    if any(not r["ocr"] for r in samples):
        flags.add("empty")
    body = []
    if first["reduced"]:
        flags.add("fraction")
    for r in sorted(samples, key=lambda r: FONTS.index(r["font"])):
        font = r["font"]
        png = b64encode(
            (ROOT / "dist" / FOLDER / "fields" / r["image"]).read_bytes()
        ).decode()
        ocr = escape(r["ocr"]) or "∅"
        if mismatch(r):
            flags.add("ocr")
            ocr = f"<em>{ocr}</em>"
        cnn = support(r["cnn"])
        if r["cnn"] <= 0.5:
            flags.add("cnn")
            cnn = f"<em>{cnn}</em>"
        mean = orders = "—"
        if q := r["qwen"]:
            mean = support(q["p_a"])
            orders = f"{support(q['ab'])} / {support(q['ba'])}"
            if q["p_a"] <= 0.5:
                flags.add("qwen")
                mean = f"<em>{mean}</em>"
            if flip(q):
                flags.add("flip")
                orders += " <em>Flip</em>"
        style = " g" if font == LABEL else ""
        body.append(f"""<div class="row{style}"><b>{font}</b>
        <img loading="lazy" alt="{font} crop of {target}" src="data:image/png;base64,{png}">
        <code>{ocr}</code><div>{cnn}</div><div>{mean}</div><small>{orders}</small></div>""")
        if r["image"] in full:
            extra = full[r["image"]]
            crop = b64encode(
                (
                    ROOT / "dist" / FOLDER / "fields" / ("full-" + r["image"])
                ).read_bytes()
            ).decode()
            raw = escape(extra["full_ocr"]) or "∅"
            if extra["full_ocr"] != r["text"]:
                raw = f"<em>{raw}</em>"
            score = support(extra["full_cnn"])
            if extra["full_cnn"] <= 0.5:
                score = f"<em>{score}</em>"
            body.append(f"""<div class="row{style}"><b>{font} · 100%</b>
            <img loading="lazy" alt="{font} with full-size fractional digits" src="data:image/png;base64,{crop}">
            <code>{raw}</code><div>{score}</div><div>—</div><small>—</small></div>""")
    note = (
        f"<p>{escape(case['note'])}</p>"
        if i in ANCHORS and not reverse and condition == 0
        else ""
    )
    return f"""<article class="{" ".join(sorted(flags))}"><header><b>{name}</b>
    <div>Target <strong>{target}</strong> · Alternative <strong>{alt}</strong></div>
    <span>{px} px · Weight {weight} · Blur {blur} · Noise {noise}{layout}</span>{note}</header>
    {"".join(body)}</article>"""


def main():
    rows = json.loads((OUT / "reads.json").read_text())
    layouts = json.loads((OUT / "layout.json").read_text())
    full = {}
    for name in ("Inter", LABEL):
        subset = layouts[name]
        images = render((fonts()[name], subset))
        for r, x in zip(subset, images, strict=True):
            Image.fromarray(255 - x[0]).save(
                ROOT / "dist" / FOLDER / "fields" / ("full-" + r["image"])
            )
            full[r["image"]] = r
    group = layouts[LABEL]
    counts = [
        (
            sum(r[k + "cnn"] <= 0.5 for r in group),
            sum(r[k + "ocr"] != r["text"] for r in group),
        )
        for k in ["", "full_"]
    ]
    info = f"""<p><b>Fraction size</b> · On {len(group)} matched {LABEL} fields, restoring fractional digits from 65% to 100% reduced CNN errors from {counts[0][0]} to {counts[1][0]} and OCR errors from {counts[0][1]} to {counts[1][1]}. The <a href="https://api.fda.gov/device/event.json?search=mdr_report_key:2973890">pump report</a> gave no numbers or scale. These synthetic layout checks are excluded from the main counts and win/loss filters.</p>"""
    groups = defaultdict(list)
    for r in rows:
        groups[r["index"], r["condition"], r["reverse"]].append(r)
    keys = sorted(groups, key=lambda k: (k[0] not in ANCHORS, k))
    with (OUT / "review.html").open("w", encoding="utf-8") as page:
        page.write(
            HEADER.replace("G01", LABEL)
            + "".join(summary([r for r in rows if r["index"] < 128]))
            + info
            + CONTROLS
        )
        for key in keys:
            page.write(comparison(key, groups[key], full))
        page.write(FOOTER)


if __name__ == "__main__":
    main()
