"""Validate image hashes and publish raw, unprompted transcriptions by evidence type."""

import hashlib
import json
from base64 import b64encode
from collections import Counter, defaultdict
from html import escape as esc

import numpy as np
from PIL import Image
from transfer import LABEL, OUT, SECOND, TMP, VIEWS
from transfer_run import FONTS

READERS = {"2b": "Qwen 2B", "08b": "Qwen 0.8B", "ocr": "Tesseract"}
GROUPS = (
    {"cases": "Meter digits"}
    if SECOND
    else {
        "cases": "Source-based fields",
        "CT marker": "Isolated CT markers",
        "CT context": "CT markers in context",
        "Decimal": "Decimal values",
    }
)


def verdict(r, m):
    v = r[m]
    if not v:
        return "blank"
    if v == r["truth"]:
        return "correct"
    if v == r["alternative"]:
        return "swap"
    return "other"


def collect():
    models = {
        k: dict(map(json.loads, (TMP / (k + ".jsonl")).read_text().splitlines()))
        for k in ["2b", "08b"]
    }
    all_rows = []
    grouped = defaultdict(list)
    for panel in ("meter",) if SECOND else ("cases", "synthetic", "context"):
        cases = json.loads(
            (OUT / ("cases.json" if SECOND else panel + ".json")).read_text()
        )
        rows = json.loads((TMP / (panel + ".json")).read_text())
        assert len(rows) == len(cases) * len(FONTS) * 8
        for r in rows:
            c = cases[r["index"]]
            pair = [c["text"], c["misread"]]
            if r["reverse"]:
                pair.reverse()
            assert pair == [r["truth"], r["alternative"]]
            path = TMP / (r["image"] + ".png")
            with Image.open(path) as im:
                assert hashlib.sha256(im.tobytes()).hexdigest() == r["image"]
            if r["view"] == 1:
                for name, cache in models.items():
                    r[name] = cache[r["image"]]
            group = "cases" if panel in ("meter", "cases") else c["kind"]
            r.update(panel=panel, group=group)
            all_rows.append(r)
            grouped[group, r["index"], r["view"], r["reverse"]].append(r)
    (OUT / "reads.json").write_text(json.dumps(all_rows, ensure_ascii=False))
    return all_rows, grouped


def summary(rows):
    result = {}
    for group in GROUPS:
        result[group] = {}
        for m in READERS:
            by_font = {}
            for f in FONTS:
                samples = [
                    r
                    for r in rows
                    if r["group"] == group
                    and r["font"] == f
                    and m in r
                    and not (group == "cases" and r["reverse"])
                ]
                keys = [(r["index"], r["view"], r["reverse"]) for r in samples]
                outcomes = [verdict(r, m) for r in samples]
                flags = np.array([v == "correct" for v in outcomes], dtype=int)
                if f == "Inter":
                    baseline = flags
                    expected = keys
                assert keys == expected and len(keys) == len(set(keys))
                delta = flags - baseline
                means = delta.reshape(len({k[0] for k in keys}), -1).mean(1)
                interval = np.quantile(
                    np.random.default_rng(7343)
                    .choice(means, (10000, len(means)))
                    .mean(1),
                    [0.025, 0.975],
                )
                by_font[f] = {
                    "n": len(samples),
                    "counts": dict(Counter(outcomes)),
                    "wins": int((delta > 0).sum()),
                    "losses": int((delta < 0).sum()),
                    "gain_pp": round(100 * delta.mean(), 2),
                    "interval_pp": list((interval * 100).round(2)),
                }
            result[group][m] = by_font
            print(
                group,
                m,
                [by_font[f]["counts"].get("correct", 0) for f in FONTS],
                len(samples),
            )
    (OUT / "stats.json").write_text(json.dumps(result, indent=2))
    return result


HEADER = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Hippocratic G03 · Clinical readings</title><style>
*{box-sizing:border-box}body{margin:auto;max-width:1160px;padding:28px 18px;background:#f6f7f9;font:15px/1.45 system-ui;font-variant-numeric:tabular-nums;color:#162535}
h1{font-size:clamp(29px,4vw,44px);letter-spacing:-.045em;margin:0}p{max-width:89ch;color:#465769;margin:8px 0 16px}a{color:#125990}summary{cursor:pointer}table{width:100%;background:white;border-collapse:collapse;font-size:14px}th,td{text-align:right;padding:6px 12px}th:first-child,td:first-child,td:nth-child(2){text-align:left}tr.start{border-top:5px solid #f6f7f9}.candidate{background:#e0f2ec}small{font-size:13px;color:#566679}nav{position:sticky;top:0;background:#f6f7f9;padding:14px 0;display:flex;align-items:center;flex-wrap:wrap;gap:8px}input,select{background:white;color:inherit;border:1px solid #bbc5cf;border-radius:7px;padding:8px;font:inherit}output{margin-left:auto}article{margin-bottom:18px;overflow:hidden;border-radius:10px;background:white}header{padding:14px 16px;background:#e8edf3}header p{margin:4px 0}.cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}section{padding:12px 14px}section+section{border-left:1px solid #e5e9ef}figure{height:78px;margin:0;display:grid;place-items:center}img{height:52px;max-width:100%;object-fit:contain}section div{display:flex;justify-content:space-between;gap:4px;margin-top:5px;flex-wrap:wrap}code{font:600 15px ui-monospace,monospace;overflow-wrap:anywhere;white-space:pre-wrap}header code{font-size:19px}small{display:block}.swap{color:#9c2b00;background:#ffe3cc}.correct{color:#08624c}.other,.blank{color:#685d73}.wide{overflow:auto}aside{background:white;padding:14px;border-radius:8px;margin:12px 0}aside p{margin:5px 0}details{margin:14px 0}
@media(max-width:800px){body{padding:14px 9px}.cols{grid-template-columns:repeat(2,minmax(0,1fr))}section{padding:8px}th,td{padding:4px;font-size:12px}select,input{width:48%;font-size:13px}nav{gap:4px}figure{height:55px}code{font-size:13px}small{font-size:12px}}
</style><h1>Can the reader tell I from 1?</h1>"""


def report():
    rows, groups = collect()
    stats = summary(rows)
    cases = json.loads((OUT / "cases.json").read_text())
    ref = [] if SECOND else json.loads((OUT / "reference.json").read_text())
    html = [
        HEADER,
        f"""<p>G03 widens the arms of capital I, extends the angled stroke on 1 and enlarges the decimal point. The gain is clearest on short simulated CT markers. The {len(cases)} reconstructed pairs include 26 where the original medium is unclear. Another {len(ref)} comparisons appear in the reference list outside scoring.</p>
    <p><b>Exact transcriptions</b> · All readers saw the image without answer choices. The first group uses the reported direction only. The three synthetic groups include both directions. Each row shows correct readings out of attempts.</p>
    <div class=wide><table><tr><th>Field</th><th>Reader</th>{"".join("<th>" + f + "</th>" for f in FONTS)}</tr>""",
    ]
    if SECOND:
        html[0] = HEADER.replace("G03", "G04").replace(
            "Can the reader tell I from 1?", "Can the reader see the decimal?"
        )
        html[
            1
        ] = f"""<p>G04 was trained on seven reproducible confusions. This check isolates numbers from {len(cases)} meter reports held out of both design searches. Some users saw the point and misinterpreted the units. This tests transcription only. These are a subset of the first trial’s reference collection.</p>
        <p>Counts use the reported direction. Reversals are shown below as controls.</p><div class=wide><table><tr><th>Field</th><th>Reader</th>{"".join("<th>" + f + "</th>" for f in FONTS)}</tr>"""
    for k, title in GROUPS.items():
        for j, m in enumerate(READERS):
            rec = stats[k][m]
            html.append(
                f'<tr class="{"start" if not j else ""}"><td>{title if not j else ""}</td><td>{READERS[m]}</td>'
            )
            for f in FONTS:
                z = rec[f]
                html.append(
                    f'<td class="{"candidate" if f == LABEL else ""}">{z["counts"].get("correct", 0)}/{z["n"]}</td>'
                )
            html.append("</tr>")
    html.append("""</table></div><details><summary>How to interpret the comparison</summary><p>Only the five previously reproduced pairs were used in the design search. The source examples are reconstructed and their original typography may be unknown. The CT panel uses the <a href="https://api.fda.gov/device/event.json?search=mdr_report_key:5292436">reported I versus 1 confusion</a>. XY I40.00 AX is an illustration from that report. The other locations are generated. The two CT panels have different values and are not a matched context experiment.</p><p>Tesseract used four sizes. Both Qwen models used the 12 px crop. They share a model family. An orange reading matches the specific alternative. A purple reading is another error or a blank (∅). Wins and losses compare G03 with Inter across available readers, so mixed results appear in both filters. The results cannot predict human error rates.</p></details>
    <nav><select aria-label="Panel"><option value="">All fields</option>""")
    for k, title in GROUPS.items():
        html.append(f'<option value="{k}">{title}</option>')
    html.append(
        """<option value="ref">Reference only</option></select><select aria-label="Outcome"><option value="">All outcomes</option><option value="win">G03 wins</option><option value="loss">G03 losses</option><option value="swap">Specific misread</option></select><input type=search placeholder="Find text or setting" aria-label="Find text or setting"><output></output></nav>"""
    )
    if SECOND:
        head = "".join(html)
        head = (
            head[: head.index("Only the five")]
            + "The displayed digits are reconstructed from incident accounts, with units omitted. "
            + head[head.index("Tesseract used") :]
        )
        html = [
            head.replace("G03", "G04").replace(
                '<option value="ref">Reference only</option>', ""
            )
        ]
    for (key, i, v, reverse), group in sorted(
        groups.items(),
        key=lambda x: (
            list(GROUPS).index(x[0][0]),
            x[0][3],
            x[0][1],
            [1, 0, 2, 3].index(x[0][2]),
        ),
    ):
        assert [r["font"] for r in group] == FONTS
        first, trial = group[:2]
        labels = set()
        for m in READERS:
            if m not in first:
                continue
            a, b = verdict(first, m), verdict(trial, m)
            if a != b and "correct" in (a, b):
                labels.add("win" if b == "correct" else "loss")
            if any(verdict(r, m) == "swap" for r in group):
                labels.add("swap")
        px, blur, w = VIEWS[v]
        note = ""
        if key == "cases":
            c = cases[i]
            note = f'<p><a href="{esc(c["source"])}">{esc(c["setting"])}</a> · {esc(c["role"])} · {c["kind"]}</p>'
            if v == 1:
                note += f"<p>{esc(c['note'])}</p>"
                if SECOND:
                    note += f"<p>Report comparison · {esc(c['original'])} vs {esc(c['interpretation'])}</p>"
        html.append(f"""<article data-group="{key}" data-flags="{" ".join(sorted(labels))}"><header>
        <small>{GROUPS[key]} · {"Synthetic reversal" if reverse else "Target"} · {px} px · Weight {w} · Blur {blur}</small>
        <code>{esc(first["truth"])}</code> &nbsp; possible misread &nbsp; <code>{esc(first["alternative"])}</code>{note}</header><div class=cols>""")
        for r in group:
            img = b64encode((TMP / (r["image"] + ".png")).read_bytes()).decode()
            html.append(f"""<section class="{"candidate" if r["font"] == LABEL else ""}"><b>{r["font"]}</b>
            <figure><img alt="{r["font"]} crop" src="data:image/png;base64,{img}"></figure>""")
            for m, name in READERS.items():
                if m in r:
                    html.append(
                        f'<div><small>{name}</small><code class="{verdict(r, m)}">{esc(r[m]) or "∅"}</code></div>'
                    )
            html.append("</section>")
        html.append("</div></article>")
    for c in ref:
        html.append(
            f"""<aside data-group="ref" data-flags=""><small>{esc(c["kind"])} · Reference only · {esc(c["role"])}</small><code>{esc(c["text"])}</code> read as <code>{esc(c["misread"])}</code><p><a href="{esc(c["source"])}">{esc(c["setting"])}</a> · {esc(c["note"])}</p></aside>"""
        )
    html.append("""<script>
    const [panel,result]=document.querySelectorAll('select'),search=document.querySelector('input');
    const items=[...document.querySelectorAll('[data-group]')].map(el=>[el,(el.querySelector('header')||el).textContent.toLowerCase()]);
    function filter(){let count=0;for(const [el,str] of items){el.hidden=!!((panel.value&&el.dataset.group!==panel.value)||(result.value&&!el.dataset.flags.includes(result.value))||!str.includes(search.value.trim().toLowerCase()));if(!el.hidden)count++}document.querySelector('output').textContent=count+' rows'}
    search.oninput=panel.onchange=result.onchange=filter;filter()</script></html>""")
    (OUT / "index.html").write_text("".join(html))


if __name__ == "__main__":
    report()
