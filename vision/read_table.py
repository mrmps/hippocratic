"""Greedy transcription with pixel- and prompt-addressed checkpoints."""
import hashlib
import json
import sys
import time
from pathlib import Path
from collections import defaultdict

from PIL import Image
from mlx_vlm import batch_generate
from run import MODEL, REV, apply_chat_template, load, snapshot_download

ROOT=Path('dist/climb' if '--climb' in sys.argv else 'dist/benchmark')
SIZE=16


def main():
    model,processor=load(snapshot_download(MODEL,revision=REV,allow_patterns=['*.json','*.safetensors','*.jinja','*.txt']))
    path=ROOT/('2b.jsonl' if '--2b' in sys.argv else '08b.jsonl')
    done=set()
    if path.exists():
        done={(r['key'],r['prompt']) for r in map(json.loads,path.open())}
    with path.open('a') as out:
        for folder,ext in [('id','.png'),('clinical','.webp')]:
            if folder=='id' and '--climb' in sys.argv:continue
            groups=defaultdict(dict)
            for row in map(json.loads,(ROOT/folder/'manifest.jsonl').open()):
                if (row['key'],row['prompt']) not in done:
                    groups[row['prompt']][row['key']]=row
            count=0
            start=time.time()
            print(folder,sum(map(len,groups.values())),flush=True)
            for prompt,group in groups.items():
                chat=apply_chat_template(processor,model.config,prompt,num_images=1,enable_thinking=False)
                keys=list(group)
                for i in range(0,len(keys),SIZE):
                    batch=keys[i:i+SIZE]
                    images=[]
                    for key in batch:
                        im=Image.open(ROOT/folder/(key+ext)).convert('RGB')
                        assert hashlib.sha256(im.tobytes()).hexdigest()==key and im.size==(320,160)
                        images.append(im)
                    outputs=batch_generate(model,processor,images=images,prompts=[chat]*len(batch),
                        max_tokens=16 if folder=='id' else 40,verbose=False).texts
                    assert len(outputs)==len(images)
                    for key,text in zip(batch,outputs):
                        print(json.dumps(dict(key=key,prompt=prompt,read=text.strip())),file=out)
                    out.flush()
                    count+=len(outputs)
                    if count<=SIZE or count%256==0:
                        print(count,round(time.time()-start,1),outputs[:3],flush=True)
            print(folder,'done',count,flush=True)


if __name__=='__main__':
    main()
