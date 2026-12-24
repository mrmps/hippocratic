import {Link} from '../generated/base/link'
import {Heading} from '../generated/base/heading'
import {Text} from '../generated/base/text'
import {readFile} from 'node:fs/promises'
import Statistics from './statistics'
import Comparison from './table'

export const dynamic = 'force-dynamic'

// Put different error mechanisms first, then show the remaining settings for each case.
const examples = ['maude-648844','clinical-1','clinical-6','clinical-17','maude-1544104','clinical-5','clinical-10','maude-1456887','clinical-15','maude-559503']
const evidence = {incident:'Incident',report:'Confusion report',policy:'Hospital policy'}

async function loadCases(ids,cropped,stats) {
  const [bench,writing] = await Promise.all(['bench','writing'].map(async file=>
    JSON.parse(await readFile('public/'+file+'.json','utf8'))))
  const crops=cropped?JSON.parse(await readFile('public/crops.json','utf8')):null
  const datasets=[bench]
  if(!ids)for(const file of ['peers','refined'])datasets.push(JSON.parse(await readFile('public/'+file+'.json','utf8')))
  if(crops?.nova)
    datasets.push(JSON.parse(await readFile('public/nova.json','utf8')))
  const cases=writing.cases.filter(c=>Boolean(c.synthetic)===ids)
  const groups=new Map()
  for(const item of cases){
    for(const setting of item.appearsIn){
      for(const side of ids?['a','b']:['a']){
        const key=[item.id,setting,side].join('~')
        groups.set(key,{
          key,mechanism:item.mechanism,originalSetting:writing.settings[item.appearsIn[0]],held:bench.held.includes(item.id),id:item.id,place:writing.settings[setting],kind:item.kind,
          intended:side==='a'?item.text:item.mistakenFor,
          alternate:side==='a'?item.mistakenFor:item.text,
          source:item.source,evidence:evidence[item.evidence]||item.evidence,
          summary:item.summary,reconstructed:item.reconstruction,reads:{}
        })
      }
    }
  }
  for(const {rows,images} of datasets)for(const [id,setting,font,side,index,text,small,large] of rows){
    const row=groups.get([id,setting,side].join('~'))
    if(!row||(!ids&&font==='Candidate'))continue
    if(row.text && row.text!==text)throw Error('Inconsistent target for '+row.key)
    row.text=text
    const [hash,,,,patch,boxes]=images[index]
    const key=[id,setting,font].join('~')
    if(crops){
      if(crops.hashes[key]!==hash||crops.rows[key]?.length!==2||!crops.boxes[key]?.length)
        throw Error('Unmatched crop data for '+key)
      const excluded=crops.excluded.includes(key)
      if(row.excluded!=null&&row.excluded!==excluded)throw Error('Inconsistent exclusion for '+key)
      row.excluded=excluded
      if(crops.nova){
        row.overlap=crops.nova.overlap.includes(id)
        row.flag=crops.nova.flags?.[id+'~'+setting]
      }
    }
    row.reads[font]={
      src:'/scenes/'+hash+(patch?'.png':'.webp'),
      boxes:crops?crops.boxes[key]:boxes,
      outputs:crops?crops.rows[key]:[small,large]
    }
    if(crops&&stats&&font!=='Nova')row.reads[font].original=[small,large]
  }
  const ordered=cases.slice().sort((a,b)=>(examples.indexOf(a.id)+1||100)-(examples.indexOf(b.id)+1||100))
  const result=[]
  for(let i=0;i<Math.max(...cases.map(c=>c.appearsIn.length));i++){
    for(const c of ordered){
      const places=c.id==='maude-648844'?['paper',...c.appearsIn.filter(p=>p!=='paper')]:c.appearsIn
      if(!places[i])continue
      for(const side of ids?['a','b']:['a'])result.push(groups.get([c.id,places[i],side].join('~')))
    }
  }
  return result
}

export default async function Page({searchParams}) {
  const {view,review,input,q}=await searchParams
  const ids=view==='ids',stats=view==='stats'
  const cropped=!ids&&input!=='scene'&&review!=='held-wins'
  const query=typeof q==='string'?q:''
  const mode=cropped||ids?'':'&input=scene'
  const rows=await loadCases(ids,cropped,stats)
  return <main>
    <nav><strong>Hippocratic</strong>
      <Link variant="muted" href="/decisions">Two possible readings</Link>
      <Link variant="muted" href="/misreads">Reported misreadings</Link>
      <Link variant="muted" href="/read">Reading test</Link>
      <Link aria-current={!ids&&!stats?'page':undefined} variant={ids||stats?'muted':'default'} href={cropped||ids?"/":"/?input=scene"}>Clinical cases</Link>
      <Link aria-current={ids?'page':undefined} variant={ids?'default':'muted'} href="/?view=ids">Identifier tests</Link>
      <Link aria-current={stats?'page':undefined} variant={stats?'default':'muted'} href={"/?view=stats"+mode}>Full results</Link>
      <Link variant="muted" href={cropped?"/crops.csv":"/bench.csv"} download>{cropped?"Crop readings":"All readings"} ↓</Link>
      <Link variant="muted" href={ids?'/HippocraticID.zip':rows[0].reads.Nova?'/HippocraticNova.zip':'/HippocraticRefined.zip'} download>Font kit ↓</Link>
    </nav>
    <Heading level={1} size="xl3">{stats?'Clinical results':ids?'Identifier tests':'Clinical text mix-ups'}</Heading>
    {!stats&&<Text size="sm" tone="muted">{ids?'Fictional identifiers test similar letters and digits. Each member of a pair appears as the target in its own row.':'Compare the intended text and possible misreading across fonts. The scenes are simulations based on reports and guidance. They do not establish how often a mix-up occurs.'}</Text>}
    {!ids&&<div className="protocol">
      <div>{cropped?<><b>Target only</b> · Each orange box is read separately. We join the readings in display order. The surrounding scene is for context.</>:<><b>Full scene · original run</b> · Models could read a clock, heading or neighboring field. Scores include those errors.</>}</div>
      <Link href={'/?'+new URLSearchParams({...(stats?{view:'stats'}:{}),...(cropped?{input:'scene'}:{}),...(query?{q:query}:{})})}>{cropped?'View original readings':'View target readings'}</Link>
    </div>}
    {stats?<Statistics rows={rows} cropped={cropped}/>:<Comparison key={String(ids)+review+cropped+query} review={review} rows={rows} ids={ids} cropped={cropped} queryText={query}/>}
    <footer>Qwen3.5 0.8B and 2B {cropped?'read isolated crops resized to fit a 256 × 64 canvas. Each paired reading requires both labels to match.':'read the original scenes without boxes.'} Exact matches include case, punctuation and spacing. These scores do not measure human legibility or clinical safety.</footer>
  </main>
}
