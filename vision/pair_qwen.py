"""Local Qwen forced choice. Run with dist/vision-env/bin/python vision/pair_qwen.py input.json output.json."""

import argparse
import json
import os
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"

import mlx.core as mx
from huggingface_hub import snapshot_download
from mlx_vlm import apply_chat_template, load
from mlx_vlm.utils import prepare_inputs
from PIL import Image

MODEL = "mlx-community/Qwen3.5-0.8B-4bit"
REV = "da28692b5f139cb0ec58a356b437486b7dac7462"
PROMPT = "Which text exactly matches the image? Check signs and decimal points. Answer only A or B.\nA: {}\nB: {}"


def read_pairs(rows, batch_size=32):
    model, processor = load(
        snapshot_download(
            MODEL,
            revision=REV,
            allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.txt"],
            local_files_only=True,
        )
    )
    encode = processor.tokenizer.encode
    (a,), (b,) = [encode(label, add_special_tokens=False) for label in ("A", "B")]
    labels = mx.array([a, b])

    @lru_cache(maxsize=8192)
    def question(first, second):
        text = apply_chat_template(
            processor,
            model.config,
            PROMPT.format(first, second),
            num_images=1,
            enable_thinking=False,
        )
        return text, len(encode(text, add_special_tokens=False))

    groups = defaultdict(list)
    for i, row in enumerate(rows):
        with Image.open(row["image"]) as image:
            size = image.size
        for reverse in (False, True):
            first, second = (row["b"], row["a"]) if reverse else (row["a"], row["b"])
            if (
                not all(
                    isinstance(x, str) and x.strip() and "<|" not in x and "\n" not in x
                    for x in (first, second)
                )
                or first == second
            ):
                raise ValueError(f"Invalid choices for image {i}")
            text, tokens = question(first, second)
            groups[size, tokens].append((i, reverse, text))

    results = [{} for _ in rows]
    for group in groups.values():
        for start in range(0, len(group), batch_size):
            batch = group[start : start + batch_size]
            images = []
            for i, _, _ in batch:
                with Image.open(rows[i]["image"]) as image:
                    images.append(image.convert("RGB"))
            data = prepare_inputs(
                processor, images=images, prompts=[q for _, _, q in batch]
            )
            if not mx.all(data["attention_mask"]).item():
                raise ValueError("Unexpected padding in pair batch")
            logits = model(
                input_ids=data["input_ids"],
                pixel_values=data["pixel_values"],
                image_grid_thw=data["image_grid_thw"],
                logits_to_keep=1,
            ).logits
            probabilities = mx.softmax(
                logits[:, -1, :][:, labels].astype(mx.float32), axis=-1
            )
            for (i, reverse, _), pair in zip(
                batch, probabilities.tolist(), strict=True
            ):
                results[i]["ba" if reverse else "ab"] = pair[int(reverse)]
    for result in results:
        result["p_a"] = (result["ab"] + result["ba"]) / 2
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("Batch size must be positive")
    output = read_pairs(json.loads(args.input.read_text()), args.batch_size)
    args.output.write_text(json.dumps(output, allow_nan=False) + "\n")
