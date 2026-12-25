"""Parallel BF16 checkpoint transcription of isolated clinical typography crops."""

import io
import json
from pathlib import Path

import modal

app = modal.App("hippocratic-ocr")
weights = modal.Volume.from_name("hippocratic-ocr-weights", create_if_missing=True)
models = {
    "small": ("Qwen/Qwen3.5-0.8B", "2fc06364715b967f1860aea9cf38778875588b17"),
    "large": ("Qwen/Qwen3.5-2B", "15852e8c16360a2fea060d615a32b45270f8a8fc"),
}
cpu = modal.Image.debian_slim(python_version="3.12").uv_pip_install(
    "huggingface_hub==1.8.0"
)


@app.function(image=cpu, volumes={"/weights": weights}, timeout=900)
def stage(which):
    from huggingface_hub import snapshot_download

    name, rev = models[which]
    path = Path("/weights") / rev
    snapshot_download(
        name,
        revision=rev,
        local_dir=str(path),
        allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.txt"],
    )
    assert any(path.glob("*.safetensors"))
    weights.commit()
    return which, rev


@app.local_entrypoint()
def prepare():
    print(list(stage.map(list(models))))


image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("vllm==0.23.0")
    .env(
        {
            "VLLM_WORKER_MULTIPROC_METHOD": "spawn",
            "HF_HUB_OFFLINE": "1",
            "VLLM_NO_USAGE_STATS": "1",
        }
    )
    .uv_pip_install(
        "transformers==5.8.1", "peft==0.19.1", "flash-linear-attention==0.5.0"
    )
)


@app.cls(
    image=image,
    gpu="H100",
    max_containers=8,
    scaledown_window=8,
    cpu=4,
    memory=24000,
    volumes={"/weights": weights},
    timeout=900,
)
class Reader:
    which: str = modal.parameter()

    @modal.enter()
    def load(self):
        import torch
        from transformers import AutoProcessor, Qwen3_5ForConditionalGeneration

        torch.set_num_threads(3)
        path = "/weights/" + models[self.which][1]
        self.processor = AutoProcessor.from_pretrained(path)
        self.model = Qwen3_5ForConditionalGeneration.from_pretrained(
            path,
            dtype=torch.bfloat16,
            device_map={"": "cuda"},
            attn_implementation="sdpa",
        ).eval()
        prompt = "Read this single line. Reply with the exact characters only, as plain text on one line. Preserve punctuation, case and spaces. No JSON, no markdown, no explanation."
        self.chat = self.processor.apply_chat_template(
            [
                {
                    "role": "user",
                    "content": [{"type": "image"}, {"type": "text", "text": prompt}],
                }
            ],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )

    @modal.method()
    def transcribe(self, batch):
        import torch
        from PIL import Image

        imgs = []
        for key, png in batch:
            im = Image.open(io.BytesIO(png)).convert("RGB")
            scale = min(248 / im.width, 60 / im.height)
            im = im.resize(
                (round(im.width * scale), round(im.height * scale)),
                Image.Resampling.BICUBIC,
            )
            tile = Image.new("RGB", (256, 64), "white")
            tile.paste(im, ((256 - im.width) // 2, (64 - im.height) // 2))
            imgs.append(tile)
        x = self.processor(
            text=[self.chat] * len(imgs), images=imgs, return_tensors="pt", padding=True
        ).to("cuda")
        with torch.inference_mode():
            ids = self.model.generate(**x, do_sample=False, max_new_tokens=32)
        text = self.processor.batch_decode(
            ids[:, x.input_ids.shape[1] :],
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )
        return [(k, t.strip()) for (k, _), t in zip(batch, text, strict=True)]


def dispatch(source):
    import re
    from concurrent.futures import ThreadPoolExecutor

    folder = Path(".cache/shared")
    assert source in ("base", "additional", "learn", "both", "recheck", "review")
    recheck = source in ("recheck", "review")
    rows = json.loads((folder / (source + ".json")).read_text())
    size = 48 if recheck else 96
    keys = list(dict.fromkeys(k for row in rows for k in row["crops"].values()))
    assert all(re.fullmatch("[a-f0-9]{24}", k) for k in keys)

    if recheck:
        keys.reverse()

    def collect(which):
        dest = folder / ((source + "-" if recheck else "") + which + ".jsonl")
        dest.touch()
        old = {} if recheck else dict(map(json.loads, dest.read_text().splitlines()))
        todo = [k for k in keys if k not in old]

        def batches():
            for i in range(0, len(todo), size):
                yield [
                    (k, (folder / "images" / (k + ".png")).read_bytes())
                    for k in todo[i : i + size]
                ]

        reader = Reader(which=which)
        n = 0
        with dest.open("w" if recheck else "a") as f:
            for results in reader.transcribe.map(batches(), order_outputs=False):
                for item in results:
                    print(json.dumps(item), file=f)
                f.flush()
                n += len(results)
                print(which, n, len(todo), flush=True)
        assert n == len(todo)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(collect, models))


@app.local_entrypoint()
def run(source: str = "base"):
    dispatch(source)


@app.local_entrypoint()
def finish(python: str):
    """Finish the two development rounds on the original shared panel."""
    import subprocess

    dispatch("additional")
    subprocess.run([python, "benchmark/shared_select.py", "lock"], check=True)
    dispatch("additional")


@app.local_entrypoint()
def confirm(python: str):
    """Lock Lead on the first panel, test all designs on confirmation, replay losses."""
    import subprocess

    def local(script, action):
        subprocess.run(
            [python, "benchmark/shared_" + script + ".py", action], check=True
        )

    dispatch("learn")
    local("learn", "lock")
    local("holdout", "render")
    dispatch("both")
    local("audit", "recheck")
    local("review", "prepare")
    dispatch("recheck")
    dispatch("review")
    local("audit", "publish")
    local("review", "report")
