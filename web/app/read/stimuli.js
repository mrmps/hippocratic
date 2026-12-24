import {readFile} from 'node:fs/promises'

async function load(name) {
  return JSON.parse(await readFile('public/'+name+'.json','utf8'))
}

export async function stimuli() {
  const [writing,bench,nova,crops]=await Promise.all(['writing','bench','nova','crops'].map(load))
  const cases=new Map(writing.cases.filter(c=>!c.synthetic).map(c=>[c.id,c]))
  const inter=new Map(bench.rows.filter(([id,,face])=>face==='Inter'&&cases.has(id))
    .map(([id,setting,,,index,text])=>[id+'~'+setting,{hash:bench.images[index][0],text}]))
  const pairs=[]
  for(const [id,setting,face,,index,expected] of nova.rows) {
    const item=cases.get(id)
    if(!item)continue
    const key=id+'~'+setting
    const ref=inter.get(key)
    const a=key+'~Inter',b=key+'~Nova'
    if(face!=='Nova'||ref?.text!==expected||crops.hashes[a]!==ref.hash||
       crops.hashes[b]!==nova.images[index][0])throw Error('Unmatched reading stimulus '+key)
    if(crops.excluded.includes(a)||crops.excluded.includes(b))continue
    const labels=expected.split(' | ')
    const separateUnit=key==='maude-772389~meter'
    const count=separateUnit?2:labels.length
    if(labels[0]!==item.text||(labels.length===2&&labels[1]!==item.mistakenFor)||
       crops.boxes[a].length!==count||crops.boxes[b].length!==count)throw Error('Unexpected fields '+key)
    for(const [i,label] of labels.entries()) {
      const boxA=crops.boxes[a][i],boxB=crops.boxes[b][i]
      // Both fonts need at least 10 source pixels of text height before the 4px crop padding.
      if(Math.min(boxA[3],boxB[3])<14||setting==='syringe'||key==='maude-1079816~vial')continue
      const other=i===0?item.mistakenFor:item.text
      const text=separateUnit?label.split(' ')[0]:label
      const alternate=separateUnit?other.split(' ')[0]:other
      if(/[^ -~]/.test(text+alternate))continue
      pairs.push({
        key:key+'~'+i,id,place:writing.settings[setting],kind:item.kind,text,alternate,
        held:bench.held.includes(id),
        Inter:{src:'/scenes/'+ref.hash+'.webp',box:boxA},
        Nova:{src:'/scenes/'+crops.hashes[b]+'.webp',box:boxB}
      })
    }
  }
  const example = pairs.find(pair => pair.text === '31.4' && pair.place === 'Glucose meter')
  return {example,pool:pairs.filter(p => p.id !== example.id && p.text !== example.text)}
}
