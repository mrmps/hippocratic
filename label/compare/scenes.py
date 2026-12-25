"""Build an intervention-specific index from the actual strings shown in the gallery."""

import json
import shutil
from pathlib import Path

import uharfbuzz as hb

site = Path("dist/explorer")
source = Path("compare")
excerpts = json.loads((source / "excerpts.json").read_text())
face = hb.Font(hb.Face(Path("dist/lab/Hippocratic-Regular.ttf").read_bytes()))


def marked(text):
    def shape(enabled):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(face, buf, {"ss01": enabled})
        return [g.codepoint for g in buf.glyph_infos], [
            p.x_advance for p in buf.glyph_positions
        ]

    plain, widths = shape(False)
    active, after = shape(True)
    assert widths == after, text
    return plain != active


rows = []
for item in json.loads((site / "comparison/index.json").read_text())["cases"]:
    row = {
        k: item[k]
        for k in (
            "id",
            "a",
            "b",
            "title",
            "summary",
            "source",
            "reading",
            "synthetic",
            "mechanism",
            "status",
            "evidence",
        )
        if k in item
    }
    row["pixelPair"] = [row["a"], row["b"]]
    if row["id"] in excerpts:
        row["title"], row["a"], row["b"], row["relation"] = excerpts[row["id"]]
        row["kind"] = "Report wording"
    elif row["synthetic"]:
        row["kind"] = "Synthetic"
    elif item.get("reconstruction"):
        row["kind"] = "Reconstructed pair"
    else:
        row["kind"] = "Source terms"
    if row["id"] == "clinical-5":
        row["reading"] = True
    rows.append(row)

for addition in json.loads((source / "additions.json").read_text()):
    rows.append(
        dict(
            addition,
            reading=addition["relation"] == "Read as",
            synthetic=False,
            kind="Report wording",
            mechanism="boundary" if addition["id"].startswith("ismp-") else "decimal",
        )
    )

assert len({r["id"] for r in rows}) == len(rows)
for r in rows:
    r["marks"] = [marked(r["a"]), marked(r["b"])]
    # Exclude physical obstructions and shorter duplicates of the same reports.
    r["focus"] = (
        r["id"]
        not in (
            "ismp-glucose-popup",
            "decimal-vincristine",
            "clinical-4",
            "ismp-boundary",
        )
        and not r["synthetic"]
        and any(r["marks"])
        and (
            r["reading"]
            or r["mechanism"] in ("decimal", "boundary", "join")
            or r["id"] == "maude-428000"
        )
    )
(site / "scenes.json").write_text(json.dumps(rows, ensure_ascii=False))
for name in ("cases.html", "trial.js"):
    shutil.copyfile(source / name, site / name)
for name in ("blank.png", "vial.js"):
    shutil.copyfile(Path("bottles") / name, site / name)
