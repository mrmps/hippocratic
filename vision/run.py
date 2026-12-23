"""Matched, synthetic, single-image transcription. Run from the repository root."""
import hashlib
import io
import itertools
import json
import math
import random
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from huggingface_hub import snapshot_download
from mlx_vlm import apply_chat_template, load, stream_generate
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MODEL = 'mlx-community/Qwen3.5-0.8B-4bit'
REV = 'da28692b5f139cb0ec58a356b437486b7dac7462'
PROMPT = 'Transcribe the text exactly. Output only the text in the image, preserving case and punctuation.'
OUT = Path('dist/vision')
if '--2b' in sys.argv:
    MODEL = 'mlx-community/Qwen3.5-2B-4bit'
    REV = '674aaa7240b91e8012fcad5d791b7dfe5ba90207'
    OUT = Path('dist/vision2')
FACES = {
    'Liberation Sans':'regular.woff2',
    'Hippocratic':'Hippocratic-Regular.woff2',
    'Inter':'inter-latin-400-normal.woff2',
    'Atkinson':'atkinson-hyperlegible-next-latin-400-normal.woff2',
    'ID trial':'id-Regular.woff2',
}
SIZES = [12, 20]
BLURS = [0, 0.65]


def examples():
    # Counterbalance both confusable positions in 12 different contexts.
    for x, y in ['18','82','53','24','79','35','68','96','42','17','89','63']:
        for a, b in itertools.product('O0','I1'):
            yield 'ID', a+x+b+y
    for a, b in itertools.product('ABTX','2679'):
        yield 'Control', a+b+'K'+str(9-int(b))
    for digits in ['12','24','31','45','57','68','76','83','92','10','20','30','50','60','80','90']:
        yield 'Decimal', digits[0]+'.'+digits[1]
        yield 'Integer', digits


def render(text, face, blur):
    image = Image.new('RGB',(160,64),'#f8f9f7')
    draw = ImageDraw.Draw(image)
    width = draw.textlength(text, font=face)
    assert 0 < width < 150
    draw.text((80,32),text,font=face,anchor='mm',fill='#17212a')
    if blur:
        image = image.filter(ImageFilter.GaussianBlur(blur))
    return image, width


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    path = snapshot_download(MODEL, revision=REV, allow_patterns=['*.json','*.safetensors','*.jinja','*.txt'])
    model, processor = load(path)
    prompt = apply_chat_template(processor, model.config, PROMPT, num_images=1, enable_thinking=False)
    fonts = {}
    hashes = {}
    for label, file in FACES.items():
        src = Path('dist/room')/file
        hashes[label] = hashlib.sha256(src.read_bytes()).hexdigest()
        font = TTFont(src, recalcTimestamp=False)
        font.flavor = None
        buffer = io.BytesIO()
        font.save(buffer)
        for size in SIZES:
            fonts[label,size] = ImageFont.truetype(io.BytesIO(buffer.getvalue()),size)
    jobs = [(kind,text,name,size,blur) for kind,text in examples()
            for name,size,blur in itertools.product(FACES,SIZES,BLURS)
            if name!='ID trial' or kind in ['ID','Control']]
    random.Random(4907).shuffle(jobs)
    cache = {}
    with (OUT/'predictions.jsonl').open('w') as output:
        for i,(kind,text,name,size,blur) in enumerate(jobs):
            crop,width = render(text,fonts[name,size],blur)
            key = hashlib.sha256(crop.tobytes()).hexdigest()
            if key not in cache:
                # Only the image and the invariant instruction reach the model.
                image = crop.resize((480,192),Image.Resampling.BICUBIC)
                tokens, probs = [], []
                for t in stream_generate(model,processor,prompt,image=image,max_tokens=12,temperature=0):
                    if t.finish_reason is None:
                        tokens.append(t.text)
                        probs.append(math.exp(t.logprobs[t.token].item()))
                cache[key] = (''.join(tokens).strip(),round(min(probs,default=0),6))
                crop.save(OUT/(key+'.png'))
            read,confidence = cache[key]
            row = dict(kind=kind,text=text,font=name,size=size,blur=blur,width=width,image=key,
                       read=read,correct=read==text,minToken=confidence)
            print(json.dumps(row),file=output,flush=True)
            if i%200==0:
                print(i,len(jobs),len(cache),flush=True)
    (OUT/'run.json').write_text(json.dumps(dict(model=MODEL,revision=REV,prompt=PROMPT,
        fonts=hashes,images=len(cache),observations=len(jobs)),indent=2))


if __name__ == '__main__':
    main()
