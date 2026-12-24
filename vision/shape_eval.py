"""Score one locked finalist. No held-out results are inputs to selection."""

import json
import subprocess
from concurrent.futures import ProcessPoolExecutor

from pair_climb import build, score_images
from pair_data import ANCHORS
from pair_rank import png
from PIL import Image
from shape_ocr import infer
from shape_search import (
    D01,
    DEST,
    LABEL,
    TMP,
    reader,
)


def fonts():
    p = tuple(json.loads((DEST / "selection.json").read_text())[0]["p"])
    return {"Inter": "Inter", LABEL: p, "Control": p[:6], "D01": D01, "Arial": "Arial"}


def main():
    pairs = json.loads((DEST / "cases.json").read_text())["fresh"] + ANCHORS
    rows = []
    q = []
    m, t = reader()
    names = fonts()
    with ProcessPoolExecutor(12) as pool:
        for name, x in zip(
            names,
            pool.map(build, [(p, pairs, 81931) for p in names.values()]),
            strict=True,
        ):
            cnn = score_images(m, t, x)
            assert max(abs(cnn + score_images(m, t, x[:, [0, 2, 1]]) - 1)) < 1e-4
            for j, (pr, img) in enumerate(zip(cnn, x, strict=True)):
                i = j // 8
                c = j % 8 // 2
                a, b, red = pairs[i]
                if j % 2:
                    a, b = b, a
                path = TMP / f"{name}-{j}.png"
                png(img[0], path)
                ask = name in ("Inter", LABEL, "Control") and (c == 1 or i >= 128)
                if ask:
                    q.append({"image": str(path), "a": a, "b": b})
                rows.append(
                    {
                        "font": name,
                        "index": i,
                        "condition": c,
                        "reverse": bool(j % 2),
                        "reduced": red,
                        "text": a,
                        "alternative": b,
                        "cnn": float(pr),
                        "image": path.name,
                        "qwen": ask,
                    }
                )
            if name == "Inter":
                all_images = []
            all_images.extend(x[:, 0])
        blank = TMP / "blank.png"
        Image.new("RGB", (256, 64), "white").save(blank)
        q.extend({"image": str(blank), "a": a, "b": b} for a, b, _ in pairs)
        (TMP / "questions.json").write_text(json.dumps(q))
        proc = subprocess.Popen(
            [
                "dist/vision-env/bin/python",
                "vision/pair_qwen.py",
                str(TMP / "questions.json"),
                str(DEST / "qwen.json"),
            ]
        )
        ocr = [
            s
            for batch in pool.map(
                infer, [all_images[i : i + 64] for i in range(0, len(rows), 64)]
            )
            for s in batch
        ]
        for row, s in zip(rows, ocr, strict=True):
            row["ocr"] = s
        (TMP / "reads.json").write_text(json.dumps(rows))
        assert proc.wait() == 0
    join()


def join():
    rows = json.loads((TMP / "reads.json").read_text())
    q = json.loads((DEST / "qwen.json").read_text())
    assert len(q) == sum(r["qwen"] for r in rows) + 131
    for r in rows:
        r["qwen"] = q.pop(0) if r["qwen"] else None
    (DEST / "reads.json").write_text(json.dumps(rows, ensure_ascii=False))
    print("blank mean support", sum(x["p_a"] for x in q) / len(q))


if __name__ == "__main__":
    main()
