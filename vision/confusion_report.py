"""Assemble an offline, case-level audit after both unprompted readers finish."""

import hashlib
import json
from base64 import b64encode
from collections import Counter, defaultdict
from html import escape as e
from pathlib import Path

from confusions import FONTS, OUT, TMP, VIEWS
from PIL import Image


def verdict(s, r):
    def clean(t):
        return t.strip().replace("−", "-").replace("μ", "µ")

    if not clean(s):
        return "blank"
    if clean(s) == clean(r["text"]):
        return "correct"
    if clean(s) == clean(r["misread"]):
        return "swap"
    if clean(s).replace(" ", "") == clean(r["misread"]).replace(" ", ""):
        return "spacing"
    return "other"


def load():
    cases = json.loads(Path("vision/confusions.json").read_text())
    rows = json.loads((TMP / "rows.json").read_text())
    models = [
        dict(map(json.loads, (TMP / (m + ".jsonl")).open())) for m in ("08b", "2b")
    ]
    assert len(rows) == len(cases) * 3 * 16
    counts = defaultdict(Counter)
    hits = defaultdict(set)
    unexpected = defaultdict(set)
    groups = defaultdict(list)
    for row in rows:
        i, f, v, k = [row[t] for t in ("i", "font", "view", "key")]
        with Image.open(TMP / (k + ".png")) as im:
            assert hashlib.sha256(im.tobytes()).hexdigest() == k
        outputs = {"Tesseract": row["ocr"]}
        if not row["repeat"]:
            outputs.update({"0.8B": models[0][k], "2B": models[1][k]})
        for name, value in outputs.items():
            status = verdict(value, cases[i])
            counts[name + " / " + f][status] += 1
            if status == "other":
                a, b = (
                    t.replace(" ", "").replace("−", "-")
                    for t in (cases[i]["text"], value)
                )
                changes = [(left, right) for left, right in zip(a, b) if left != right]
                if (
                    len(a) == len(b)
                    and len(changes) == 1
                    and all(c.isascii() and c.isalnum() for c in changes[0])
                    and a.lower() != b.lower()
                ):
                    unexpected[i, f, name, value].add(v)
            if status == "swap":
                hits[i, f, name].add(v)
        row["outputs"] = outputs
        groups[i, f, v].append(row)
    for i, r in enumerate(cases):
        r["discoveries"] = [
            {"font": f, "reader": m, "output": t, "views": sorted(v)}
            for (j, f, m, t), v in unexpected.items()
            if j == i and len(v) >= 2
        ]
        r["matches"] = [
            {"font": f, "reader": m, "views": sorted(v)}
            for (j, f, m), v in hits.items()
            if i == j
        ]
        r["repeat"] = any(len(s["views"]) >= 2 for s in r["matches"])
    return cases, rows, counts, groups


HEADER = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Clinical misreadings · Hippocratic</title>
<style>
*{box-sizing:border-box}body{font:15px/1.5 system-ui;color:#1c2832;background:#f5f6f8;margin:0 auto;max-width:1130px;padding:28px 20px}h1,h2,p{margin:0 0 10px}h1{font-size:clamp(26px,4vw,42px);letter-spacing:-.045em}h2{font-size:20px;letter-spacing:-.02em}p{max-width:85ch;color:#475768}a{color:#185c93}nav{background:#f5f6f8;position:sticky;top:0;padding:12px 0;z-index:2;display:flex;align-items:center;gap:10px;flex-wrap:wrap}select,input{font:inherit;color:inherit;padding:8px;background:white;border:1px solid #c1cad4;border-radius:7px;max-width:100%}output{margin-left:auto}
article{border-radius:10px;background:white;margin-bottom:24px;overflow:hidden}header{padding:18px 20px}header p{margin:7px 0}small{color:#596a7a}code{font:600 15px ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere}h2 code{font-size:20px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:#e7ebef}
section{background:white;padding:10px 15px}section b{display:block}figure{height:72px;display:grid;place-items:center;margin:0}img{height:54px;max-width:100%;object-fit:contain}section div{display:grid;grid-template-columns:85px 1fr;gap:6px;align-items:baseline;padding:2px 0}.view{padding:6px 18px;background:#edf1f5;font-size:13px}.swap{color:#9b300c;background:#ffdfce}.spacing{color:#6b309e;background:#f4ebfa}.other,.blank{color:#65554e}section small img{height:22px;display:block;max-width:78px}.correct{color:#0e6354}details{margin:10px 0}summary{cursor:pointer}table{border-collapse:collapse;font-size:14px}th,td{padding:4px 12px;text-align:right}td:first-child,th:first-child{text-align:left}tr{border-bottom:1px solid #dce2e8}.scroll{overflow:auto}
@media(max-width:740px){body{padding:14px 9px;font-size:14px}.grid{grid-template-columns:1fr}section{padding:8px 14px}header{padding:12px}figure{height:55px}nav{gap:4px}input,select{font-size:13px;padding:7px;width:48%}output{margin:0;font-size:12px}}
</style><h1>Which mistakes happened again?</h1>"""


def page():
    cases, rows, counts, g = load()
    out = [HEADER]
    n = sum(bool(r["matches"]) for r in cases)
    repeated = sum(r["repeat"] for r in cases)
    out.append(f"""<p>Across {len(cases)} text pairs, at least one reader produced the exact alternative in <b>{n}</b>. Only <b>{repeated}</b> recurred at two or more sizes with the same font and reader.</p>
    <p>Every crop is a reconstruction. The readers saw only the target, without choices. <b class=swap>Orange</b> marks the specified misreading. Green matches the target. Purple matches the alternative only after removing spaces and is excluded from the exact count. Other text and blanks (∅) count separately. Machine results cannot estimate clinical risk.</p>
    <details><summary>Reader results and method</summary><p>Qwen3.5 0.8B and 2B transcribed the first image at each size. Tesseract 5.5.3 used unrestricted English OCR on that image and three additional subpixel positions, shown as thumbnails. Each additional position also varies light noise. Only surrounding whitespace, minus versus hyphen and the two forms of mu are normalized. Conditions and positions are matched across fonts. The separate model-only filter finds additional single letter or digit substitutions after removing spaces, excluding case-only changes. The same reader must produce the same string on the same font across at least two sizes.</p><div class=scroll><table><tr><th>Reader / font</th><th>Correct</th><th>Specified misread</th><th>Spacing</th><th>Other</th><th>Blank</th></tr>""")
    for k, c in sorted(counts.items()):
        out.append(
            "<tr><td>"
            + k
            + "</td>"
            + "".join(
                f"<td>{c[t]}</td>"
                for t in ["correct", "swap", "spacing", "other", "blank"]
            )
            + "</tr>"
        )
    out.append(
        """</table></div></details><nav><select aria-label="Filter cases"><option value="">All text pairs</option><option value="repeat">Repeated misread</option><option value="hit">Any exact misread</option><option value="discovery">Other recurring swaps</option><option value="physician">Physician involved</option><option value="reported">Reported pairs</option><option value="miss">Never reproduced</option></select><input type=search placeholder="Search text or setting" aria-label="Search cases"><output></output></nav>"""
    )
    for i in sorted(
        range(len(cases)),
        key=lambda i: (
            not cases[i]["repeat"],
            not cases[i]["matches"],
            -len(cases[i]["matches"]),
            i,
        ),
    ):
        r = cases[i]
        flags = ["hit" if r["matches"] else "miss"]
        discovery = ""
        if r["discoveries"]:
            flags.append("discovery")
            readings = ", ".join(
                f"<code>{e(t)}</code>"
                for t in sorted({x["output"] for x in r["discoveries"]})
            )
            discovery = f"<p><b>Model only</b> · Also read as {readings} at multiple sizes. These additional readings are absent from the specified pair.</p>"
        if r["repeat"]:
            flags.append("repeat")
        if any(
            s in r["role"].lower()
            for s in ["surgeon", "physician", "doctor", "radiology fellow"]
        ):
            flags.append("physician")
        if r["basis"] == "Reported":
            flags.append("reported")
        label = (
            "Repeated"
            if r["repeat"]
            else "Observed"
            if r["matches"]
            else "Never reproduced"
        )
        out.append(f"""<article class="{" ".join(flags)}"><header><h2><code>{e(r["text"])}</code> &nbsp; possible misread &nbsp; <code>{e(r["misread"])}</code></h2>
        <b>{e(r["setting"])} · {e(r["role"])}</b><p>{e(r["note"])}</p>
        <a href="{e(r["source"])}">Source</a> · {r["basis"]} · <b>{label}</b>{discovery}</header>""")
        for v, (px, blur, w) in enumerate(VIEWS):
            out.append(
                f"<div class=view>{px} px · Weight {w} · Blur {blur} px</div><div class=grid>"
            )
            for f in FONTS:
                samples = g[i, f, v]
                assert [s["repeat"] for s in samples] == [0, 1, 2, 3]
                crop = b64encode(
                    (TMP / (samples[0]["key"] + ".png")).read_bytes()
                ).decode()
                out.append(
                    f'<section><b>{f}</b><figure><img alt="{f} field" src="data:image/png;base64,{crop}"></figure>'
                )
                for j, s in enumerate(samples):
                    for name, text in s["outputs"].items():
                        tag = name
                        if j:
                            repeat = b64encode(
                                (TMP / (s["key"] + ".png")).read_bytes()
                            ).decode()
                            tag = f'OCR {j + 1}<img alt="OCR position {j + 1}" src="data:image/png;base64,{repeat}">'
                        out.append(
                            f"<div><small>{tag}</small><code class={verdict(text, r)}>{e(text) or '∅'}</code></div>"
                        )
                out.append("</section>")
            out.append("</div>")
        out.append("</article>")
    out.append(
        "<aside><h2>Handwriting · excluded from font scoring</h2><p>These incidents involved handwriting. The text below is normalized for reference.</p>"
    )
    for r in json.loads(Path("vision/handwritten.json").read_text()):
        out.append(
            f'<p><a href="{e(r["source"])}">{e(r["text"])}</a> read as <b>{e(r["misread"])}</b>. {e(r["note"])}</p>'
        )
    out.append("""</aside><script>
    const sel=document.querySelector('select'),input=document.querySelector('input'),items=[...document.querySelectorAll('article')];
    function update(){let n=0;for(const a of items){a.hidden=!!((sel.value&&!a.classList.contains(sel.value))||!a.querySelector('header').textContent.toLowerCase().includes(input.value.trim().toLowerCase()));if(!a.hidden)n++}document.querySelector('output').textContent=n+' pairs';document.querySelector('aside').hidden=!!(sel.value||input.value)}
    input.oninput=sel.onchange=update;update()</script></html>""")
    (OUT / "index.html").write_text("".join(out))
    (OUT / "results.json").write_text(
        json.dumps({"counts": counts, "cases": cases, "rows": rows}, ensure_ascii=False)
    )
    print(n, repeated, counts)
    for r in cases:
        if r["matches"]:
            print(r["text"], r["misread"], r["repeat"], len(r["matches"]))


if __name__ == "__main__":
    page()
