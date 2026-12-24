"""Audit frozen exports against raw transcription logs, RGB images and per-field crops."""

import csv
import gzip
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from crop_reads import PROMPT, padded_boxes, reads
from inter_search import ART, REF, SCENES, TARGETS, WEB, rows, split
from PIL import Image

models = ("08b", "2b")
raw = [reads(Path("dist/crop-reads") / (m + ".jsonl")) for m in models]
counts = defaultdict(Counter)
cases = defaultdict(list)
tokens = {}
audit = io.StringIO()
writer = csv.writer(audit, lineterminator="\n")
writer.writerow(
    [
        "dataset",
        "case",
        "setting",
        "font",
        "model",
        "target",
        "output",
        "classification",
        "image",
        "input_tokens",
    ]
)


def category(t, v):
    if t == v:
        return "exact"
    if not v.strip():
        return "empty"
    if v in ("08:46 11/03", "Medication", "Study ID CT AXIAL") or re.fullmatch(
        r"(Single Vial\s*)+", v
    ):
        return "possible wrong field"
    if " | " in t:
        a, b = t.split(" | ")
        if (
            v.startswith(a)
            and v.endswith(b)
            and re.fullmatch(r"[\s|]+", v[len(a) : -len(b)])
        ):
            return "separator only"
    if "</think>" in v or "\n" in v or "```" in v or re.search(r"(.)\1{7}", v):
        return "generation artifact"
    if v in (r"$\mu g$", r"$\mu \mathrm { g }$") and t == "μg":
        return "equivalent math notation"
    if v in (r"$\uparrow 80$", r"$\uparrow 8 0$") and t == "↑80":
        return "equivalent math notation"
    if "$" in v:
        return "math markup"
    if "".join(t.split()) == "".join(v.split()):
        return "whitespace only"
    if t.casefold() == v.casefold():
        return "case only"
    if "." in t and t.replace(".", "") == v:
        return "dropped decimal"
    return "other mismatch"


def record(dataset, i, p, f, j, t, v, h, keys=()):
    tag = category(t, v)
    counts[dataset][tag] += 1
    writer.writerow([dataset, i, p, f, models[j], t, v, tag, h, " ".join(keys)])


@lru_cache(maxsize=4096)
def verify_image(folder, h):
    file = folder / (h + ".webp")
    if not file.is_file():
        file = file.with_suffix(".png")
    im = Image.open(file).convert("RGB")
    assert im.size == (320, 160) and hashlib.sha256(im.tobytes()).hexdigest() == h, h
    return im


def verify_crop(dataset, i, p, f, t, values, h, boxes, folder):
    scene = verify_image(folder, h)
    assert len(boxes) == len(t.split(" | ")) + int((i, p) == ("maude-772389", "meter"))
    if " | " in t:
        axis = 1 if p in ("ehr", "syringe") else 0
        assert boxes[0][axis] < boxes[1][axis], (i, p, f)
    keys = []
    for x, y, w, b in boxes:
        assert 0 <= x < x + w <= 320 and 0 <= y < y + b <= 160
        key = (h, x, y, w, b)
        if key not in tokens:
            scale = min(248 / w, 60 / b)
            field = scene.crop((x, y, x + w, y + b)).resize(
                (round(w * scale), round(b * scale)), Image.Resampling.BICUBIC
            )
            frame = Image.new("RGB", (256, 64), field.getpixel((0, 0)))
            frame.paste(field, ((256 - field.width) // 2, (64 - field.height) // 2))
            tokens[key] = hashlib.sha256(PROMPT.encode() + frame.tobytes()).hexdigest()
        keys.append(tokens[key])
    sep = " " if (i, p) == ("maude-772389", "meter") else " | "
    for j, v in enumerate(values):
        assert sep.join(raw[j][k] for k in keys) == v, (i, p, f, v)
        record(dataset, i, p, f, j, t, v, h, keys)
    if dataset == "clinical":
        cases[i, p].append([f, t, *values])


def historical():
    lookup = defaultdict(set)
    for root in ("benchmark", "climb", "refine", "extra", "peers"):
        for j, m in enumerate(models):
            with Path(f"dist/{root}/{m}.jsonl").open() as log:
                for r in map(json.loads,log):
                    lookup[j, r["key"], r["prompt"]].add(r["read"])
    for row in csv.DictReader((WEB / "bench.csv").open(newline="")):
        i, p, f, h, t = (
            row[k] for k in ("case", "setting", "font", "rgb_sha256", "expected")
        )
        verify_image(WEB / "scenes", h)
        for j, k in enumerate(("Qwen3.5-0.8B", "Qwen3.5-2B")):
            v = row[k]
            assert v in lookup[j, h, row["prompt"]], (i, p, f, h, j)
            record("scene" if (i, p) in TARGETS else "identifiers", i, p, f, j, t, v, h)


def run():
    historical()
    print("Original scene logs verified", flush=True)
    table = json.loads((WEB / "crops.json").read_text())
    assert table["prompt"] == REF["prompt"] == PROMPT
    for r in csv.DictReader((WEB / "crops.csv").open(newline="")):
        i, p, f, t, h = [
            r[k] for k in ("case", "setting", "font", "expected", "scene_rgb_sha256")
        ]
        values = [r[k] for k in ("Qwen3.5-0.8B", "Qwen3.5-2B")]
        key = f"{i}~{p}~{f}"
        assert (
            h == table["hashes"][key]
            and values == table["rows"][key]
            and t == TARGETS[i, p]
        )
        assert (r["scored"] == "true") == (split(i, p) != "excluded")
        boxes = json.loads(r["boxes_xywh"])
        assert boxes == table["boxes"][key]
        verify_crop(
            "clinical" if r["scored"] == "true" else "excluded",
            i,
            p,
            f,
            t,
            values,
            h,
            boxes,
            WEB / "scenes",
        )
    assert len(cases) == 582 and all(
        len({r[0] for r in group}) == len(group) == 16 for group in cases.values()
    )
    print("Clinical crops verified", flush=True)
    lookup = {
        (r["id"], r["p"], r["font"]): r
        for phase in ("first", "second", "third", "fourth", "external")
        for r in rows(phase)
    }

    def verify(dataset, i, p, f, t, values, h):
        r = lookup.pop((i, p, f))
        assert t == r["expected"] and h == r["key"]
        verify_crop(
            dataset,
            i,
            p,
            f,
            t,
            values,
            h,
            padded_boxes(f"{i}~{p}~{f}", r["boxes"]),
            SCENES,
        )

    with gzip.open(ART / "search.csv.gz", "rt") as fp:
        for r in csv.DictReader(fp):
            i, p, f = r["case"], r["setting"], r["variant"]
            assert split(i, p) == "search" and r["expected"] == TARGETS[i, p]
            assert [r["Inter 0.8B"], r["Inter 2B"]] == REF["rows"][f"{i}~{p}~Inter"]
            verify(
                "search", i, p, f, r["expected"], [r["0.8B"], r["2B"]], r["rgb_sha256"]
            )
    for r in csv.DictReader((ART / "medications.csv").open()):
        for f in ("Inter", "Nova"):
            verify(
                "external",
                r["id"],
                r["setting"],
                f,
                r["expected"],
                [r[f + " 0.8B"], r[f + " 2B"]],
                r[f + " hash"],
            )
    assert not lookup
    tight = defaultdict(list)
    for r in csv.DictReader((ART / "padding.csv").open()):
        tight[r["case"], r["setting"], r["font"]].append(r)
    assert len(tight) == 284
    for (i, p, f), pair in tight.items():
        key = f"{i}~{p}~{f}"
        assert [r["model"] for r in pair] == ["0.8B", "2B"]
        assert [r["original"] for r in pair] == table["rows"][key] and split(
            i, p
        ) == "held"
        boxes = [[x, y + 2, w, h - 4] for x, y, w, h in table["boxes"][key]]
        assert all(
            json.loads(r["tight_xywh"]) == boxes and r["scene"] == table["hashes"][key]
            for r in pair
        )
        verify_crop(
            "padding",
            i,
            p,
            f,
            TARGETS[i, p],
            [r["tight"] for r in pair],
            pair[0]["scene"],
            boxes,
            WEB / "scenes",
        )
    (ART / "audit.csv.gz").write_bytes(
        gzip.compress(audit.getvalue().encode(), mtime=0)
    )
    consensus = []
    for (i, p), group in sorted(cases.items()):
        for j, m in enumerate(models):
            value, n = Counter(row[2 + j] for row in group).most_common(1)[0]
            if n >= 12 and value != group[0][1]:
                consensus.append(
                    {
                        "case": i,
                        "setting": p,
                        "model": m,
                        "expected": group[0][1],
                        "output": value,
                        "fonts": n,
                    }
                )
    summary = {
        "counts": counts,
        "total": sum(sum(c.values()) for c in counts.values()),
        "commonErrors": consensus,
    }
    print(counts, flush=True)
    (ART / "audit.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    run()
