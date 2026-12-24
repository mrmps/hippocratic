"""Read each target independently with the pinned, cached MLX models.

From the repository root, prepare web/public via web/prepare.mjs. Run this
script with the vision environment, once per model (default, then --2b).
Finally run with --pack to assemble results only when both runs are complete.
"""

import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

from mlx_vlm import batch_generate
from PIL import Image
from run import MODEL, REV, apply_chat_template, load, snapshot_download

PROMPT = 'Read this single line. Reply with the exact characters only, as plain text on one line. Preserve punctuation, case and spaces. No JSON, no markdown, no explanation.'
PUBLIC = Path('web/public')
CACHE = Path('dist/crop-reads')
CACHE.mkdir(exist_ok=True)


def inputs():
    items = {}
    for source in ['bench', 'peers', 'refined']:
        data = json.loads((PUBLIC / (source + '.json')).read_text())
        for case, place, font, side, i, *_ in data['rows']:
            digest, _, _, _, patch, boxes = data['images'][i]
            if patch or font == 'Candidate':
                continue
            items[f'{case}~{place}~{font}'] = (digest, boxes)
    assert len(items) == 583 * 15
    for key, (digest, boxes) in items.items():
        yield key, digest, padded_boxes(key, boxes)


def padded_boxes(key, boxes):
    # The focus spans in these scenes cover only the point or part of the number.
    if key.startswith('clinical-1~fax~'):
        boxes = [[135, 66, 70, 21]]
    if key.startswith('maude-2973890~pump~'):
        boxes = [[100, 55, 100, 50]]
    return [[max(0, x - 3), max(0, y - 2), w + 6, h + 4] for x, y, w, h in boxes]


def prepare(items=None, folder=PUBLIC / "scenes"):
    crops, tasks, rects = {}, {}, {}
    for key, digest, boxes in sorted(
        inputs() if items is None else items, key=lambda r: (not r[0].startswith(('maude-624911~meter', 'maude-648844~paper')), r[0])
    ):
        scene = Image.open(folder / (digest + '.webp')).convert('RGB')
        assert hashlib.sha256(scene.tobytes()).hexdigest() == digest, key
        tasks[key] = []
        rects[key] = boxes
        for x, y, w, h in boxes:
            assert 0 <= x < x + w <= scene.width and 0 <= y < y + h <= scene.height, key
            crop = scene.crop((x, y, x + w, y + h))
            scale = min(60 / h, 248 / w)
            crop = crop.resize((round(w * scale), round(h * scale)), Image.Resampling.BICUBIC)
            pad = Image.new('RGB', (256, 64), crop.getpixel((0, 0)))
            pad.paste(crop, ((256 - crop.width) // 2, (64 - crop.height) // 2))
            token = hashlib.sha256(PROMPT.encode() + pad.tobytes()).hexdigest()
            tasks[key].append(token)
            crops[token] = pad
    return crops, tasks, rects


def reads(path):
    return dict(map(json.loads, path.open())) if path.exists() else {}


def main():
    crops, tasks, rects = prepare()
    paths = [CACHE / '08b.jsonl', CACHE / '2b.jsonl']
    if '--pack' in sys.argv:
        outputs = [reads(p) for p in paths]
        rows = {}
        for key, tokens in tasks.items():
            # This meter has a separate region for its unit, not a pair of labels.
            sep = ' ' if key.startswith('maude-772389~meter~') else ' | '
            rows[key] = [sep.join(d[t] for t in tokens) for d in outputs]
        # Both EHR choices are visibly truncated in this scene across all fonts.
        excluded = [key for key in tasks if key.startswith('maude-17564476~ehr~')]
        assert len(excluded) == 15
        payload = {
            'prompt': PROMPT,
            'rows': rows,
            'boxes': rects,
            'excluded': excluded,
            'hashes': {key: digest for key, digest, _ in inputs()},
        }
        Path('vision/table/crops.json.gz').write_bytes(
            gzip.compress(json.dumps(payload, separators=(',', ':')).encode(), mtime=0)
        )
        return
    infer(crops, paths['--2b' in sys.argv])


def infer(crops, path):
    done = reads(path)
    keys = [token for token in crops if token not in done]
    print(MODEL, len(keys), flush=True)
    if not keys:
        return
    model, processor = load(
        snapshot_download(
            MODEL,
            revision=REV,
            allow_patterns=['*.json', '*.safetensors', '*.jinja', '*.txt'],
            local_files_only=True,
        )
    )
    chat = apply_chat_template(processor, model.config, PROMPT, num_images=1, enable_thinking=False)
    start = time.time()
    with path.open('a') as out:
        for i in range(0, len(keys), 96):
            batch = keys[i : i + 96]
            texts = batch_generate(
                model,
                processor,
                images=[crops[k] for k in batch],
                prompts=[chat] * len(batch),
                max_tokens=20,
                verbose=False,
            ).texts
            for k, text in zip(batch, texts, strict=True):
                print(json.dumps([k, text.strip()]), file=out)
            out.flush()
            print(i + len(batch), round(time.time() - start, 1), texts[:2], flush=True)


if __name__ == '__main__':
    main()
