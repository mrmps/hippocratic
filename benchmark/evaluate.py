"""Run from the research site root. No answers are included in model prompts."""

import hashlib
import io
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shape_ocr import infer

TRIAL = os.environ.get("TRIAL", "original")
assert TRIAL in ("original", "compact")
P = Path("public") if TRIAL == "original" else Path("public/compact")
CACHE = Path(".cache") / TRIAL
VIEWS = [(16, 0.15, 400), (12, 0.45, 400), (11, 0.65, 700), (10, 0.75, 400)]
FONTS = ["inter", "arial", "hippocratic"]
MODELS = {
    "small": (
        "mlx-community/Qwen3.5-0.8B-4bit",
        "da28692b5f139cb0ec58a356b437486b7dac7462",
    ),
    "large": (
        "mlx-community/Qwen3.5-2B-4bit",
        "674aaa7240b91e8012fcad5d791b7dfe5ba90207",
    ),
}


def read(path):
    return json.loads(path.read_text())


def cases():
    return [
        {
            "text": c["text"],
            "setting": c["category"],
            "source": c.get("source"),
            "misread": c.get("alternative"),
            "kind": "Synthetic",
        }
        for c in read(P / "panel.json")
    ] + [
        dict(c, kind="Reconstruction", note=c["kind"] + ". " + c["note"])
        for c in read(P / "reconstructions.json")
    ]


@lru_cache(None)
def face(name, w):
    if name == "arial":
        path = Path("/System/Library/Fonts/Supplemental") / (
            "Arial Bold.ttf" if w == 700 else "Arial.ttf"
        )
        f = TTFont(path)
    else:
        n = "Research" if name == "hippocratic" else "Inter"
        f = TTFont(P / f"{n}-{w}.woff2")
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    return ImageFont.truetype(io.BytesIO(b.getvalue()), 64), set(f.getBestCmap())


def render(job, *, views=VIEWS, get_face=face, inputs=P / "inputs", ocr=True):
    i, c, name = job
    rows = []
    for j, (size, blur, w) in enumerate(views):
        ft, chars = get_face(name, w)
        s = c["text"]
        assert all(ord(x) in chars for x in s), (s, name)
        width = round(ft.getlength(s)) + 112
        im = Image.new("L", (width, 100))
        ImageDraw.Draw(im).text((56, 74), s, fill=255, font=ft, anchor="ls")
        l, t, r, b = im.getbbox()
        assert min(l, t, width - r, 100 - b) > 4, (s, name)
        rng = np.random.default_rng(271828 + i * 10 + j)
        dx, dy = rng.uniform(-0.48, 0.48, 2) * 64 / size
        a = im.transform(
            im.size,
            Image.Transform.AFFINE,
            (1, 0, dx, 0, 1, dy),
            Image.Resampling.BILINEAR,
        )
        a = a.resize(
            (round(width * size / 64), round(100 * size / 64)), Image.Resampling.LANCZOS
        ).filter(ImageFilter.GaussianBlur(blur))
        ink = (
            (np.array(a, dtype=float) + rng.normal(0, 3, a.size[::-1]))
            .clip(0, 255)
            .astype("uint8")
        )
        image = Image.fromarray(255 - ink)
        key = hashlib.sha256(image.tobytes() + str(image.size).encode()).hexdigest()[
            :24
        ]
        image.save(inputs / f"{key}.png")
        rows.append([key, infer([ink], numeric=False)[0] if ocr else None])
    return rows


def vlm(which, names, view=1):
    keys = [r[view][0] for n in names for r in read(CACHE / (n + ".json"))]
    transcribe(which, keys, CACHE, P / "inputs")


def transcribe(which, keys, cache, inputs):
    path = cache / (which + ".jsonl")
    path.touch()
    done = dict(map(json.loads, path.read_text().splitlines()))
    keys = list(dict.fromkeys(k for k in keys if k not in done))
    if not keys:
        return
    from huggingface_hub import snapshot_download
    from mlx_vlm import apply_chat_template, batch_generate, load

    model_id, rev = MODELS[which]
    model, processor = load(
        snapshot_download(
            model_id,
            revision=rev,
            allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.txt"],
            local_files_only=True,
        )
    )
    prompt = "Read this single line. Reply with the exact characters only, as plain text on one line. Preserve punctuation, case and spaces. No JSON, no markdown, no explanation."
    chat = apply_chat_template(
        processor, model.config, prompt, num_images=1, enable_thinking=False
    )
    with path.open("a") as out:
        for start in range(0, len(keys), 96):
            batch = keys[start : start + 96]
            imgs = []
            for key in batch:
                im = Image.open(inputs / f"{key}.png").convert("RGB")
                scale = min(248 / im.width, 60 / im.height)
                im = im.resize(
                    (round(im.width * scale), round(im.height * scale)),
                    Image.Resampling.BICUBIC,
                )
                tile = Image.new("RGB", (256, 64), "white")
                tile.paste(im, ((256 - im.width) // 2, (64 - im.height) // 2))
                imgs.append(tile)
            res = batch_generate(
                model,
                processor,
                images=imgs,
                prompts=[chat] * len(imgs),
                max_tokens=32,
                verbose=False,
            )
            for k, t in zip(batch, res.texts, strict=True):
                print(json.dumps([k, t.strip()]), file=out)
            out.flush()
            print(which, start + len(batch), len(keys), flush=True)


def pack():
    data = {n: read(CACHE / (n + ".json")) for n in FONTS}
    models = {
        m: dict(map(json.loads, (CACHE / (m + ".jsonl")).read_text().splitlines()))
        for m in MODELS
    }
    rows = []
    for i, c in enumerate(cases()):
        for j, (size, blur, w) in enumerate(VIEWS):
            for m, reader in [
                ("ocr", "Tesseract"),
                ("small", "Qwen 0.8B"),
                ("large", "Qwen 2B"),
            ]:
                if j != 1 and m != "ocr":
                    if TRIAL != "compact" or j != 3:
                        continue
                    reader += " (10px stress)"
                r = dict(
                    c,
                    field=i,
                    reader=reader,
                    view=f"{size}px " + ("regular" if w == 400 else "bold"),
                )
                for n in FONTS:
                    key, t = data[n][i][j]
                    r[n] = t if m == "ocr" else models[m][key]
                    r[n + "Image"] = f"/inputs/{key}.png"
                rows.append(r)
    (P / "results.json").write_text(
        json.dumps(
            {
                "rows": rows,
                "method": "Exact transcription, including spaces and punctuation. Tesseract reads four sizes per field. Both Qwen models read the 12px version. The reconstructions were available during development.",
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True, parents=True)
    action = sys.argv[1]
    names = sys.argv[2:] or FONTS
    if action == "render":
        for n in names:
            with ProcessPoolExecutor(6) as pool:
                rows = list(
                    pool.map(render, [(i, c, n) for i, c in enumerate(cases())])
                )
            (CACHE / (n + ".json")).write_text(json.dumps(rows))
    elif action in MODELS:
        vlm(action, names, 3 if os.environ.get("STRESS") else 1)
    elif action == "pack":
        pack()
    else:
        raise ValueError(action)
