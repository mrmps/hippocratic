"""Score complementary blinded forms offline. Supply one export per independent reader."""

import argparse
import json
import re
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from uuid import UUID

VERSION = "nova-panel-1"
FONTS = {"Inter", "Nova"}
FIELDS = ("scored", "excluded", "inter_exact", "nova_exact", "wins", "losses")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(items):
    obj = dict(items)
    require(len(obj) == len(items), "Duplicate JSON key")
    return obj


def load(path):
    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    require(
        isinstance(obj, dict)
        and obj.get("version") == VERSION
        and obj.get("ms") == 350,
        "Unexpected version or flash duration",
    )
    return obj


def number(n, low, high):
    return type(n) in (int, float) and low <= n <= high


def manifest(path):
    forms = load(path)["forms"]
    require(isinstance(forms, dict) and forms, "Missing forms")
    for form, trials in forms.items():
        require(
            re.fullmatch("[1-4][AB]", form)
            and isinstance(trials, list)
            and len(trials) == 24,
            "Invalid form or trial count",
        )
        for trial in trials:
            require(
                all(
                    isinstance(trial[k], str) and trial[k].strip()
                    for k in ("key", "place", "kind", "text")
                )
                and trial["text"] == trial["text"].strip()
                and len(trial["text"]) <= 100
                and trial["font"] in FONTS
                and re.fullmatch(r"scenes/[0-9a-f]{64}\.webp", trial["src"]),
                "Invalid target, font or scene",
            )
            x, y, w, h = trial["box"]
            require(
                number(x, 0, 320)
                and number(y, 0, 160)
                and number(w, 1, 320 - x)
                and number(h, 1, 160 - y),
                "Cue outside image",
            )
        require(
            len({r["key"] for r in trials})
            == len({r["text"].casefold() for r in trials})
            == 24
            and sum(r["font"] == "Nova" for r in trials) == 12,
            "Repeated targets or imbalanced form",
        )
    for form, trials in forms.items():
        other = forms[form[0] + ("B" if form[1] == "A" else "A")]
        for a, b in zip(trials, other):
            require(
                a["font"] != b["font"]
                and all(a[k] == b[k] for k in ("key", "place", "kind", "text", "box")),
                "Mismatched complementary forms",
            )
    return forms


def collect(forms, paths):
    groups = defaultdict(lambda: {"A": {}, "B": {}})
    seen = set()
    for path in paths:
        r = load(path)
        require(
            set(r) == {"version", "ms", "form", "id", "width", "dpr", "answers"}
            and r["form"] in forms,
            "Invalid export or unknown form",
        )
        uid = UUID(r["id"])
        require(
            uid.version == 4 and str(uid) == r["id"] and uid not in seen,
            "Invalid or duplicate response ID",
        )
        seen.add(uid)
        require(
            number(r["width"], 1, 520) and number(r["dpr"], 0.01, 100),
            "Invalid display dimensions",
        )
        answers = r["answers"]
        require(isinstance(answers, list) and len(answers) == 24, "Incomplete response")
        for a, trial in zip(answers, forms[r["form"]]):
            require(
                set(a) == {"key", "typed", "exposureMs", "interrupted"}
                and a["key"] == trial["key"]
                and isinstance(a["typed"], str)
                and len(a["typed"]) <= 100
                and isinstance(a["interrupted"], bool)
                and number(a["exposureMs"], 0, 60000),
                "Unexpected response fields, trial sequence, timing or text",
            )
        group = (r["form"][0], r["ms"], r["width"], r["dpr"])
        groups[group][r["form"][1]][uid] = answers
    return groups


def table(key, headers, rows):
    def cells(tag, values):
        return (
            "<tr>"
            + "".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in values)
            + "</tr>"
        )

    return (
        f'<div><table id="{key}"><thead>'
        + cells("th", headers)
        + "</thead><tbody>"
        + "".join(cells("td", row) for row in rows)
        + "</tbody></table></div>"
    )


def counts(stats):
    return [stats[k] for k in FIELDS]


def report(forms, groups):
    group_rows, reader_rows, target_rows = [], [], []
    controls = []
    total = Counter()
    for (block, ms, width, dpr), sides in sorted(groups.items()):
        label = f"{block} · {ms} ms · {width} px · {dpr}×"
        a, b = sides["A"], sides["B"]
        trials = forms[block + "A"]
        same = {
            x["key"] for x, y in zip(trials, forms[block + "B"]) if x["src"] == y["src"]
        }
        group = Counter(
            files=len(a) + len(b),
            reader_pairs=min(len(a), len(b)),
            unpaired=abs(len(a) - len(b)),
        )
        targets = [Counter() for _ in trials]
        for index, (left, right) in enumerate(zip(sorted(a), sorted(b)), 1):
            pair = Counter()
            for t, stats, x, y in zip(trials, targets, a[left], b[right]):
                if any(
                    r["interrupted"] or abs(r["exposureMs"] - ms) > 40 for r in (x, y)
                ):
                    observation = Counter(excluded=1)
                else:
                    nova, inter = (x, y) if t["font"] == "Nova" else (y, x)
                    n, i = [int(r["typed"].strip() == t["text"]) for r in (nova, inter)]
                    observation = Counter(
                        scored=1,
                        nova_exact=n,
                        inter_exact=i,
                        wins=int(n > i),
                        losses=int(i > n),
                        both_correct=n and i,
                        both_missed=int(not (n or i)),
                    )
                stats.update(observation)
                if t["key"] in same:
                    pair["controls"] += 1
                else:
                    pair.update(observation)
            group.update(pair)
            reader_rows.append(
                [
                    label,
                    index,
                    *counts(pair),
                    pair["wins"] - pair["losses"] if pair["scored"] else "—",
                ]
            )
        if group["reader_pairs"]:
            for t, stats in zip(trials, targets):
                if t["key"] in same:
                    controls.append(
                        [
                            label,
                            t["place"],
                            t["text"],
                            stats["scored"],
                            stats["excluded"],
                            stats["wins"] + stats["losses"],
                        ]
                    )
                else:
                    target_rows.append([label, t["place"], t["text"], *counts(stats)])
        group_rows.append(
            [
                label,
                len(a),
                len(b),
                group["reader_pairs"],
                group["unpaired"],
                *counts(group),
            ]
        )
        total.update(group)
    columns = ["Scored", "Excluded", "Inter", "Nova", "Wins", "Losses"]
    summary = {
        k: total[k]
        for k in (
            "files",
            "reader_pairs",
            "unpaired",
            *FIELDS,
            "controls",
            "both_correct",
            "both_missed",
        )
    }
    body = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Hippocratic Nova and Inter · Reader comparison</title>
<style>body{{font:16px/1.5 system-ui;color:#152d30;margin:auto;max-width:1150px;padding:3vw}}
h1,h2{{line-height:1.15;letter-spacing:-.035em}}p{{max-width:80ch}}div{{overflow:auto}}
table{{border-collapse:collapse;width:100%;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{padding:9px;text-align:right;border-bottom:1px solid #cad9da}}th{{background:#e9f4f1}}
td:first-child,th:first-child,#targets td:nth-child(-n+3){{text-align:left}}#targets td:nth-child(3){{font:600 15px monospace;white-space:pre}}
</style><h1>Hippocratic Nova and Inter</h1>
<p>{total["files"]} exports · {total["reader_pairs"]} matched reader pairs · {total["unpaired"]} unpaired exports · {total["scored"]} scored comparisons · {total["excluded"]} excluded comparisons</p>
<p>Each form shows each target once. Complementary forms show opposite fonts in the same positions.
Within each block, duration, image width and pixel ratio, we match A and B readers by sorted random response IDs.
Use one export per independent reader. Files cannot establish identity, prior exposure or authenticity.</p>
<p>Inter and Nova columns count exact answers. A win means only Nova was correct. A loss means only Inter was correct.
Skips count as misses. We ignore outer whitespace. If either flash was interrupted or off by more than 40 ms, both readings are excluded.</p>
<p>Compare matched reader pairs within each group. Multiple targets from a single pair are dependent.
These descriptive results do not establish clinical benefit or safety.</p>"""
    if not total["scored"]:
        body += "<p><strong>No matched readings to score.</strong></p>"
    else:
        body += (
            "<h2>Exact readings across matched pairs</h2><p>"
            + " · ".join(
                f"{label} {total[key]} / {total['scored']} ({total[key] / total['scored']:.1%})"
                for label, key in (("Inter", "inter_exact"), ("Nova", "nova_exact"))
            )
            + "</p>"
        )
    body += "<h2>Groups</h2>" + table(
        "groups",
        [
            "Block · flash · width · pixel ratio",
            "A",
            "B",
            "Pairs",
            "Unpaired",
            *columns,
        ],
        group_rows,
    )
    body += "<h2>Reader pairs</h2>" + table(
        "readers", ["Group", "Pair", *columns, "Net"], reader_rows
    )
    body += "<h2>First readings by target</h2>" + table(
        "targets", ["Group", "Setting", "Target", *columns], target_rows
    )
    body += (
        "<h2>Identical images</h2><p>These controls show how often readers differ when the pixels are identical. They are excluded from font scores.</p>"
        + table(
            "controls",
            ["Group", "Setting", "Target", "Scored", "Excluded", "Only one correct"],
            controls,
        )
    )
    return body + "</html>", summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("responses", nargs="*", type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_intermixed_args()
    try:
        require(args.out.suffix.lower() == ".html", "Choose an HTML output file")
        forms = manifest(args.manifest)
        html, summary = report(forms, collect(forms, args.responses))
        args.out.write_text(html, encoding="utf-8")
        print(json.dumps(summary))
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
