"""Regenerate target rectangles from the staged scenes, then run pack_table.py --stage."""
import asyncio
import gzip
import json
from pathlib import Path

import clinical_capture as cap


async def main():
    data=json.loads((cap.SITE/'writing.json').read_text())
    cases=[c for c in data['cases'] if not c.get('synthetic')]
    cap.FONTS.append('Clinical')
    rows=list(cap.jobs(cases))
    batches=iter([rows[i:i+16] for i in range(0,len(rows),16)])
    async with cap.async_playwright() as pw:
        browser=await pw.chromium.launch()
        await asyncio.gather(*(cap.worker(browser,cases,batches,None,bounds_only=True) for _ in range(6)))
        await browser.close()
    boxes={}
    for row in rows:
        rects=row['boxes']
        assert rects and all(0<=x<x+w<=320 and 0<=y<y+h<=160 for x,y,w,h in rects),row
        boxes['~'.join(row[k] for k in ('id','p','font'))]=rects
    Path('vision/table/boxes.json.gz').write_bytes(gzip.compress(json.dumps(boxes,separators=(',',':')).encode(),mtime=0))


if __name__=='__main__':
    asyncio.run(main())
