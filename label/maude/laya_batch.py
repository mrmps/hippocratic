"""Optional Context Modal fallback using the open Laya classifier.dev checkpoint.
MODAL_PROFILE=context modal run laya_batch.py --root /tmp/hippo-data
"""
import json
import hashlib
import re
import math
from pathlib import Path
import zlib
import modal

MODEL = "convaiinnovations/laya"
REVISION = "1c5edc17a7acd8701df6fc341c0d179f1c62c982"


def download():
    from huggingface_hub import snapshot_download
    snapshot_download(MODEL, revision=REVISION)


image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("fastapi[standard]==0.116.1", "laya==0.3.4", "torch==2.7.1", "transformers==4.56.2")
         .run_function(download)
         .env({"USE_TF": "0", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}))
app = modal.App("hippocratic-maude-laya")


@app.cls(image=image, gpu="H100", max_containers=20, scaledown_window=15,
         timeout=300, retries=2, cpu=2)
class Worker:
    @modal.enter()
    def start(self):
        import laya
        from huggingface_hub import snapshot_download
        path = snapshot_download(MODEL, revision=REVISION, local_files_only=True)
        self.agent = laya.load(path, device="cuda")
        if self.agent.device.type != "cuda":
            raise RuntimeError("GPU unavailable")

    @modal.method()
    def predict(self, data):
        import torch
        from laya.common import (QTYPES, build_sequence, collate_items,
                                 confidence_from_probs, temp_bucket)
        task = json.loads(zlib.decompress(data))
        labels = task["labels"]
        q = dict(t="choice", ins="Which category fits? " + task["instructions"],
                 crit=dict.fromkeys(labels))
        agent = self.agent
        tok = agent.tok
        head, markers = build_sequence(tok, "", q)
        if len(markers) != len(labels):
            raise ValueError("label overflow")
        room = agent.cfg.get("max_len", 512) - len(head)
        texts = [s.replace(tok.mask_token, " ") for s in task["inputs"]]
        tokens = tok(texts, add_special_tokens=False, verbose=False)["input_ids"]
        kind = QTYPES["choice"]
        k = len(labels)
        scale = agent.temperature_by_options.get(temp_bucket(kind, k), agent.temperature[kind])
        windows = []
        for i, ids in enumerate(tokens):
            for offset in range(0, max(1, len(ids)), room - 48):
                seq = head[:-1] + ids[offset:offset + room] + [tok.sep_token_id]
                windows.append((i, dict(ids=seq, markers=markers, qtype=kind)))
                if offset + room >= len(ids):
                    break
        windows.sort(key=lambda x: len(x[1]["ids"]))
        best = [None] * len(texts)
        with torch.inference_mode(), torch.autocast(device_type="cuda", dtype=agent.dtype):
            for pos in range(0, len(windows), 96):
                rows = windows[pos:pos + 96]
                batch = collate_items([[item for _, item in rows]], tok.pad_token_id)
                logits, _ = agent.model(*(batch[key].to("cuda") for key in
                                          ("input_ids", "attention_mask", "marker_pos", "marker_mask", "qtype")))
                probs = torch.softmax(logits[:, :k].float() / max(0.001, scale), -1).cpu().numpy()
                for (i, _), p in zip(rows, probs, strict=True):
                    # Keep the window with the most evidence against "other".
                    if best[i] is None or p[0] < best[i][0]:
                        best[i] = p
        return dict(model="laya-0.3.4/english@" + REVISION, windows=len(windows),
                    results=[dict(label=labels[int(p.argmax())],
                                  confidence=round(confidence_from_probs(p, k), 4)) for p in best])



base = Path(__file__).parent
cpu = (modal.Image.debian_slim(python_version="3.12").apt_install("curl")
       .pip_install("ijson==3.6.0")
       .add_local_file(base / "ingest.py", "/root/ingest.py")
       .add_local_file(base / "classify.py", "/root/classify.py"))


@app.function(image=cpu, cpu=3, memory=8192, timeout=9500, max_containers=1)
def remote_archive(parts, packed_rank, seconds):
    import os
    import tempfile
    import time
    import ingest
    from classify import classify, batches
    model = zlib.decompress(packed_rank)
    worker = Worker()
    started = time.monotonic()
    signature = hashlib.sha256(model).hexdigest()
    rank = json.loads(model)
    vocab = rank["vocab"]
    terms = re.compile(r"[a-z]{2,}")
    visual = re.compile(r"font|print size|small print|decimal point|leading zero|"
                        r"truncat|mis-?read|hard to read|illegible|look.alike|"
                        r"confus.{0,24}(?:letter|digit|name)|lettering|legib")
    short = ["other", "misread decimal", "confused letters or digits",
             "misread units", "clipped text", "hard to read text", "similar names"]

    def prepare(inputs):
        texts = [t.lower() for t in inputs]
        req = dict(inputs=texts, instructions="Select the reported issue.", labels=short)
        return zlib.compress(json.dumps(req).encode(), 1)

    def rank_batch(body, out):
        task = json.loads(body)
        texts = [t.lower() for t in task["inputs"]]
        raw = []
        for i, (text, result) in enumerate(zip(texts, out["results"], strict=True)):
            label = short.index(result["label"])
            if label:
                score = norm = 0.
                for term in sorted(set(terms.findall(text))):
                    if term in vocab:
                        w, n = vocab[term]
                        score += w
                        norm += n
                margin = rank["bias"] + score / math.sqrt(norm or 1)
                raw.append([i, label, round(margin, 5)])
                if margin < -0.7 and not visual.search(text):
                    label = 0
            result["label"] = task["labels"][label]
        out["ranking"] = dict(sha256=signature, labels=short, positives=raw)
        return out


    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        for name in ("receipts", "shards", "zips"):
            Path(name).mkdir()
        for receipt, skip in parts:
            if time.monotonic() - started >= seconds:
                return
            before = time.monotonic()
            slug, actual = ingest.process(receipt)
            if any(actual[field] != receipt[field] for field in ("zip_sha256", "rows", "shard_sha256")):
                raise ValueError(f"Snapshot mismatch for {slug}")
            shard = Path("shards") / (slug + ".tsv.gz")
            folder = Path(slug)
            folder.mkdir()
            queue = []

            def flush():
                inputs = [prepare([r[-1] for r in batch]) for _, batch in queue]
                for (index, batch), output in zip(queue, worker.predict.map(inputs), strict=True):
                    classify(folder, index, batch, lambda body: rank_batch(body, output))
                queue.clear()

            for index, batch in enumerate(batches(shard)):
                if index not in skip:
                    queue.append((index, batch))
                if len(queue) >= 160:
                    flush()
            if queue:
                flush()
            yield slug, {p.name: p.read_bytes() for p in folder.glob("*.json.gz")}
            for p in folder.iterdir():
                p.unlink()
            shard.unlink()
            (Path("zips") / (slug + ".zip")).unlink()
            time.sleep(max(0, 15 - (time.monotonic() - before)))


@app.local_entrypoint()
def main(root: str, seconds: int = 8400):
    import time
    from classify import audit
    root = Path(root)
    started = time.monotonic()
    model = zlib.compress((root / "rank.json").read_bytes())
    interruptions = 0
    while time.monotonic() - started < seconds:
        if audit(root):
            return
        coverage = json.loads((root / "classification.json").read_text())["coverage"]
        manifest = json.loads((root / "manifest.json").read_text())
        parts = []
        for slug, receipt in sorted(manifest["completed"].items()):
            if coverage.get(slug, {}).get("complete"):
                continue
            folder = root / "results" / slug
            skip = [int(p.name[:6]) for p in folder.glob("*.json.gz")]
            parts.append((receipt, skip))
        if not parts:
            time.sleep(60)
            continue
        remaining = seconds - (time.monotonic() - started)
        try:
            for slug, payload in remote_archive.remote_gen(parts, model, remaining):
                folder = root / "results" / slug
                folder.mkdir(parents=True, exist_ok=True)
                for name, data in payload.items():
                    if not re.fullmatch(r"[0-9]{6}\.json\.gz", name):
                        raise ValueError("Invalid batch filename")
                    tmp = folder / (name + ".part")
                    tmp.write_bytes(data)
                    tmp.replace(folder / name)
                print("Received", slug, len(payload), time.monotonic() - started, flush=True)
        except modal.exception.RemoteError as exc:
            if "preemption" not in str(exc).lower() or interruptions >= 8:
                raise
            interruptions += 1
            print("Resuming after preemption", interruptions, flush=True)
            time.sleep(15)
    audit(root)
