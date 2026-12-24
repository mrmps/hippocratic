'use client'
import {Input} from '../generated/base/input'
import {Link} from '../generated/base/link'
import {useState,useEffect,useRef,useDeferredValue,memo} from 'react'
import {Button} from '../generated/base/button'
import {ButtonGroup} from '../generated/base/button-group'
import {Badge} from '../generated/base/badge'
import {Select,SelectTrigger,SelectValue,SelectContent,SelectItem} from '../generated/base/select'
import {Table,TableHeader,TableHead,TableBody,TableRow,TableCell} from '../generated/base/table'
import {Progress} from '../generated/base/progress'
import {Text} from '../generated/base/text'

import {available,names,outcome,separatorOnly} from './metrics'

function options(rows,field,label) {
  return [{value:'',label},...[...new Set(rows.map(r=>r[field]))].sort().map(value=>({label:value,value}))]
}
const variants = {Win:'success',Exact:'secondary',Loss:'destructive',Wrong:'warning',Missing:'outline'}

function Choice({label,value,items,onChange}) {
  return <div className="choice">
    <Text size="sm" weight="medium">{label}</Text>
    <Select value={value} items={items} onValueChange={onChange}>
      <SelectTrigger aria-label={label}><SelectValue/></SelectTrigger>
      <SelectContent alignItemWithTrigger={false}>
        {items.map(item=><SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}
      </SelectContent>
    </Select>
  </div>
}
const labels = {all:'All rows',win:'Wins',loss:'Regressions',miss:'Both wrong',alternate:'Read as alternate'}

function difference(value,truth) {
  if (!value) return '(empty)'
  if (value===truth) return value
  let start=0,end=value.length,limit=truth.length
  while(start<end && value[start]===truth[start]) start++
  while(end>start && limit>start && value[end-1]===truth[limit-1]) {end--;limit--}
  if(start===end)return <mark>{value}</mark>
  return <>{value.slice(0,start)}<mark>{value.slice(start,end)}</mark>{value.slice(end)}</>
}

function Scene({read,label}) {
  return <>
    <div className="scene">
      <img loading="lazy" src={read.src} width="320" height="160" alt={label}/>
      {read.boxes.map(([x,y,w,h],i)=><i key={i} style={{left:(x-4)/3.2+'%',top:(y-2)/1.6+'%',width:(w+8)/3.2+'%',height:(h+4)/1.6+'%'}}/>)}
    </div>
    <div className="details">{read.boxes.map(([x,y,w,h],i)=>{
      const width=Math.min(320,Math.max(88,w+16,h*3.6))
      return <svg key={i} aria-hidden="true" viewBox={[x+w/2-width/2,y+h/2-width/7,width,width/3.5].join(' ')}>
        <image href={read.src} width="320" height="160"/>
      </svg>
    })}</div>
  </>
}

const CaseRow=memo(function CaseRow({row,fonts,reference,candidate,ids}) {
  const paired=row.text.includes(' | ')
  return <TableRow id={row.key}>
    <TableHead>
      <div className="case"><strong>{row.place}</strong>
        <div className="truth">
          <div><small>{paired?'First label':'Ground truth'}</small><b>{row.intended}</b></div>
          <div><small>{paired?'Second label':ids?'Paired identifier':row.mechanism==='name'?'Confused with':'Could be read as'}</small><b>{difference(row.alternate,row.intended)}</b></div>
        </div>
      </div>
      <div className="evidence">
        {ids && /[O0I1l]/.test(row.intended) && <small>{[...row.intended].map(c=>({O:'letter O','0':'zero',I:'capital I','1':'one',l:'lowercase L'})[c]||c).join(' · ')}</small>}
        {row.summary && <p>{row.summary}</p>}
        {row.source?<Link href={row.source} external>{row.evidence}</Link>:row.evidence}
        {!ids && row.place!==row.originalSetting && <small>Simulated in another setting</small>}
        {!ids && row.reconstructed && row.place===row.originalSetting && <small>Reconstructed example</small>}
      </div>
    </TableHead>
    {fonts.map(f=>{
      const read=row.reads[f]
      return <TableCell key={f}>
        <div className="fontName">{names[f]}</div>
        <div className="sample" style={{fontFamily:f+',Base'}}>{row.text.split(' | ').map((str,i)=><div key={i}>{str}</div>)}</div>
        {read?<><Scene read={read} label={names[f]+' · '+row.place+' · '+row.text}/>
          {read.outputs.map((value,j)=>{
            const state=f===candidate?outcome(row,reference,candidate,j):null
            const verdict=value==null?'Missing':state==='win'?'Win':state==='loss'?'Loss':value===row.text?'Exact':'Wrong'
            const format=separatorOnly(row.text,value)
            return <div className="reading" data-confusion={value===row.alternate && row.text===row.intended} key={j}><small>{j?'2B':'0.8B'}</small><code>{format?value:difference(value,row.text)}</code><Badge variant={format?'outline':variants[verdict]}>{format&&verdict==='Wrong'?'Format':verdict}</Badge>
              {format&&<small className="separator">Both labels correct. Expected “ | ” between them.</small>}</div>
          })}</>:<small>Reading unavailable</small>}
      </TableCell>
    })}
  </TableRow>
})

export default function Comparison({rows,ids,review}) {
  const choices=available(rows,ids)
  const heldWins=!ids&&review==='held-wins'
  const [fonts,setFonts]=useState(()=>heldWins?['Clinical','Refined','Arial','Inter']:choices.slice(0,4))
  const [reference,candidate]=fonts
  function changeColumn(index,font) {
    if(!font)return
    const next=[...fonts]
    const previous=next.indexOf(font)
    if(previous>=0)next[previous]=fonts[index]
    next[index]=font
    setFonts(next)
    setFilter('all')
  }
  const [place,setPlace]=useState('')
  const [kind,setKind]=useState('')
  const [query,setQuery]=useState('')
  const search=useDeferredValue(query.trim().toLowerCase())
  const [filter,setFilter]=useState(heldWins?'win':review==='loss'&&!ids?'loss':review==='alternate'&&!ids?'alternate':'all')
  const [limit,setLimit]=useState(36)
  const more=useRef(null)
  const [split,setSplit]=useState(heldWins?'held':'all')
  const active=rows.filter(r=>(split==='all'||(split==='held')===r.held)&&(!place||r.place===place)&&(!kind||r.kind===kind)&&
    (!search||[r.intended,r.alternate,r.summary,r.id,r.kind,r.place].join(' ').toLowerCase().includes(search)))
  const totals=fonts.map(f=>active.reduce(([hit,count],r)=>{
    const values=r.reads[f]?.outputs.filter(x=>typeof x==='string')||[]
    return [hit+values.filter(x=>x===r.text).length,count+values.length]
  },[0,0]))
  const counts={all:active.length,win:0,loss:0,miss:0,alternate:0}
  const shown=active.filter(row=>{
    const states=new Set([0,1].map(i=>outcome(row,reference,candidate,i)))
    if(row.text===row.intended&&fonts.some(f=>row.reads[f]?.outputs.includes(row.alternate)))states.add('alternate')
    for(const s of states)if(s&&s!=='exact')counts[s]++
    return filter==='all'||states.has(filter)
  })
  useEffect(()=>{
    if(limit>=shown.length)return
    const near=new IntersectionObserver(([entry])=>{
      if(entry.isIntersecting)setLimit(n=>n+40)
    },{rootMargin:'1600px'})
    near.observe(more.current)
    return ()=>near.disconnect()
  },[limit,shown.length])
  function clear(){setQuery('');setPlace('');setKind('');setSplit('all');setFilter('all')}
  return <>
    <section aria-label="Comparison controls">
      <div className="choice search"><Text size="sm" weight="medium">Search cases</Text>
        <Input value={query} aria-label="Search cases" placeholder={ids?'Identifier…':'Drug or dose…'} onChange={e=>setQuery(e.target.value)}/>
      </div>
      {!ids&&<Choice label="Writing" value={kind} items={options(rows,'kind','All categories')} onChange={setKind}/>}
      <Choice label="Setting" value={place} items={options(rows,'place','All settings')} onChange={setPlace}/>
      {!ids&&<Choice label="Evaluation set" value={split} items={[{label:'All placements',value:'all'},{label:'Held out',value:'held'},{label:'Design search',value:'search'}]} onChange={setSplit}/>}
    </section>
    <div className="columns">{fonts.map((font,index)=><Choice key={index}
      label={['Reference font','Font under test','Comparison 1','Comparison 2'][index]}
      value={font} items={choices.map(value=>({value,label:names[value]}))} onChange={v=>changeColumn(index,v)}/>)}</div>
    <div className="filters">
      <ButtonGroup aria-label="Model result">
        {Object.entries(labels).map(([f,label])=>
          <Button key={f} variant={f===filter?'default':'outline'} aria-pressed={f===filter} onClick={()=>setFilter(f)}>
            {label} <span>{counts[f]}</span>
          </Button>)}
      </ButtonGroup>
      <Text size="sm" tone="muted" role="status">{new Set(shown.map(r=>r.id)).size} cases · {shown.length} rows · {names[candidate]} vs {names[reference]}</Text>
      {(place||query||kind||split!=='all'||filter!=='all')&&<Button variant="ghost" size="sm" onClick={clear}>Clear filters</Button>}
    </div>
    <p>Each orange box marks the detail enlarged below. A win fixes a reference error. A loss introduces one. “Read as alternate” finds exact mix-ups in any visible font. Scores count both models before filtering by result.</p>
    <Table aria-label="Clinical text by font" containerProps={{className:'comparison'+(ids?' identifiers':'')}}>
      <TableHeader><TableRow><TableHead>Clinical setting<small>Target and potential confusion</small></TableHead>
        {fonts.map((f,i)=>{
          const [hit,count]=totals[i]
          const pct=count?100*hit/count:0
          return <TableHead key={f}>{names[f]}
            <div className="score"><b>{count?pct.toFixed(1)+'%':'—'}</b> {hit} / {count} exact</div>
            <Progress aria-label={names[f]+' exact readings'} value={pct}/>
          </TableHead>
        })}
      </TableRow></TableHeader>
      <TableBody>{shown.slice(0,limit).map(row=><CaseRow key={row.key} {...{row,fonts,reference,candidate,ids}}/>)}</TableBody>
    </Table>
    <div ref={more}/>
    {limit<shown.length&&<noscript>Enable JavaScript for filtering and continuous scrolling. The full data is available in All readings.</noscript>}
    {!shown.length && <p>No matching cases. <Button onClick={clear}>Clear filters</Button></p>}
  </>
}
