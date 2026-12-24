'use client'
import {useState} from 'react'
import {Button} from '../../generated/base/button'
import {Heading} from '../../generated/base/heading'
import {Input} from '../../generated/base/input'
import {Link} from '../../generated/base/link'
import {Table,TableHeader,TableHead,TableBody,TableRow,TableCell} from '../../generated/base/table'

const faces={Inter:'Inter',Nova:'Hippocratic Nova',Trial:'Hippocratic D01',Arial:'Arial'}
const models={cnn:'Trained reader',qwen:'Qwen 0.8B',logit:'Template check'}
const anchors=[
  ['Lens carton','https://api.fda.gov/device/event.json?search=mdr_report_key:2128516'],
  ['Surgical printout','https://crstoday.com/articles/2011-aug/my-most-difficult-case-incorrect-iol-power'],
  ['Troponin result','https://api.fda.gov/device/event.json?search=mdr_report_key:3758643']
]
function percent(p){
  if(p<.001)return '<0.1%'
  if(p>.999)return '>99.9%'
  return (p*100).toFixed(1)+'%'
}
function Cell({r}){
  return <TableCell>
    <div className="fontName">{faces[r.font]}</div>
    {r.index<3&&<div className="plate" style={{backgroundImage:'url(/decisions/frame-'+r.index+'.png)'}}><img alt="" loading="lazy" src={'/decisions/'+r.image}/></div>}
    <img loading="lazy" src={'/decisions/'+r.image} alt={faces[r.font]+' field'} width="256" height="64"/>
    <div className="prob"><small>Support</small><small>Shown</small><small>Other</small></div>
    {Object.entries(models).map(([key,label])=><div key={key} className="prob">
      <span>{label}</span><b>{percent(r[key])}</b>
      <span className={r[key]<.5?'error':''}>{percent(1-r[key])}</span>
    </div>)}
    <small className={r.flip?'error':''}>Qwen · shown first {percent(r.ab)} · second {percent(r.ba)}{r.flip?' · choice flipped':''}</small>
  </TableCell>
}

export default function Choices({groups,summary,conditions}){
  const [view,setView]=useState('All')
  const [query,setQuery]=useState('')
  const [metric,setMetric]=useState('cnn')
  const tests={
    All:()=>true,
    'Incident pairs':g=>g.Inter.index<3,
    'D01 wins':g=>g.Inter.index>=3&&g.Trial[metric]>.5&&g.Inter[metric]<=.5,
    'D01 losses':g=>g.Inter.index>=3&&g.Trial[metric]<=.5&&g.Inter[metric]>.5,
    'Close calls':g=>Object.values(g).some(r=>Math.abs(r[metric]-.5)<.1),
    'Order flips':g=>Object.values(g).some(r=>r.flip)
  }
  const selection=groups.filter(g=>tests[view](g)&&[g.Inter.text,g.Inter.alternative].some(t=>t.replace('−','-').includes(query.trim().replace('−','-'))))
  const paired=summary.paired[metric]
  const stable=f=>groups.filter(g=>g[f].index>=3&&g[f].ab>.5&&g[f].ba>.5).length
  const [period,gap,tracking,mix,scale,thickness]=summary.winner.params
  return <>
    <Heading level={2} size="xl">Held-out results</Heading>
    <p>{summary.pairs} new synthetic pairs, four display conditions and both directions per font. Lower log loss rewards confidence in the right reading and penalizes confident mistakes. The incident pairs are scored separately.</p>
    <div className="filters">{Object.entries(models).map(([m,label])=><Button key={m} size="sm" aria-pressed={m===metric} variant={m===metric?'default':'outline'} onClick={()=>setMetric(m)}>{label}</Button>)}</div>
    <Table containerProps={{className:'stats'}} aria-label="Held-out scores">
      <TableHeader><TableRow>{['Typeface','Correct','Log loss','Brier score','40–60%','Incident direction','Reverse controls'].map(t=><TableHead key={t}>{t}</TableHead>)}</TableRow></TableHeader>
      <TableBody>{Object.entries(faces).map(([f,label])=>{
        const r=summary.reserved[f][metric]
        return <TableRow key={f} data-active={f==='Trial'}><TableHead>{label}</TableHead>
          <TableCell data-label="Correct">{r.correct} / {r.n}</TableCell><TableCell data-label="Log loss">{r.logloss.toFixed(4)}</TableCell>
          <TableCell data-label="Brier score">{r.brier.toFixed(4)}</TableCell><TableCell data-label="40–60%">{r.ambiguous}</TableCell>
          <TableCell data-label="Incident">{summary.reports[f][metric].correct} / 12</TableCell><TableCell data-label="Reverse">{summary.reverse[f][metric].correct} / 12</TableCell>
        </TableRow>
      })}</TableBody>
    </Table>
    <p><b>D01 vs Inter · {paired.wins} {paired.wins===1?'win':'wins'} and {paired.losses} {paired.losses===1?'loss':'losses'}.</b> Log loss improvement {paired.mean.toFixed(4)}. The 95% interval from resampling pairs is {paired.interval[0].toFixed(4)} to {paired.interval[1].toFixed(4)}. Positive favors D01.</p>
    <p>We repeated the trained reader check with 16 variations in alignment, blur and noise on the same pairs. D01 had {summary.repeat.Trial.reserved.n-summary.repeat.Trial.reserved.correct} errors and Inter had {summary.repeat.Inter.reserved.n-summary.repeat.Inter.reserved.correct} in {summary.repeat.Inter.reserved.n} readings per font. The 95% interval for the absolute error reduction runs from {(100*summary.repeat.benefit.interval[0]).toFixed(2)} to {(100*summary.repeat.benefit.interval[1]).toFixed(2)} percentage points.</p>
    <p>Qwen saw each question twice with the choices reversed. We average its two scores for the shown text. Its preference flipped on {summary.reserved.Trial.flips} of {summary.reserved.Trial.qwen.n} D01 held-out readings. It chose correctly in both orders on {stable('Trial')} D01 readings and {stable('Inter')} Inter readings. On blank images its average departure from 50% was {(100*summary.blank.mean).toFixed(1)} percentage points.</p>
    <Heading level={2} size="xl">Compare each pair</Heading>
    <p>Wins and losses use the selected reader on held-out pairs only. Every column shows the same input field at the same scale. Scores are conditional on the two alternatives. Neither the original incident images nor the reported people’s individual response probabilities are available.</p>
    <div className="filters"><div className="search"><Input aria-label="Search values" placeholder="Find either value" value={query} onChange={e=>setQuery(e.target.value)}/></div>
      {Object.keys(tests).map(label=><Button key={label} size="sm" aria-pressed={label===view} variant={label===view?'default':'outline'} onClick={()=>setView(label)}>{label}</Button>)}
    </div>
    <p aria-live="polite">{selection.length} of {groups.length} rows</p>
    <Table containerProps={{className:'comparison'}} aria-label="Pair evidence">
      <TableHeader><TableRow><TableHead>Ground truth</TableHead>{Object.values(faces).map(n=><TableHead key={n}>{n}</TableHead>)}</TableRow></TableHeader>
      <TableBody>{selection.map(g=>{
        const r=g.Inter
        const anchor=anchors[r.index]
        const [px,blur,w,noise]=conditions[r.condition]
        return <TableRow key={r.image}>
          <TableHead>
            {anchor?<Link href={anchor[1]} target="_blank" rel="noreferrer">{anchor[0]}</Link>:'Synthetic pair '+(r.index-2)}
            <small>{anchor?(r.reverse?'Reverse control':'Reported direction'):'Held out'}</small>
            <div className="truth"><div><small>Shown</small><b>{r.text}</b></div><div><small>Other choice</small><b>{r.alternative}</b></div></div>
            <small>{px}px · Weight {w} · Blur {blur}px · Noise σ {noise}{r.reduced?' · Reduced fraction':''}</small>
            <small>Qwen with a blank image · {percent(r.blank)} for the shown option</small>
          </TableHead>
          {Object.keys(faces).map(f=><Cell key={f} r={g[f]}/>)}
        </TableRow>
      })}</TableBody>
    </Table>
    <Heading level={2} size="xl">How D01 was selected</Heading>
    <p>The {summary.model.parameters.toLocaleString('en-US')}-parameter network learned from 15,000 training examples. It compares a field with both choices rendered in a fixed reference font. We calibrated its confidence on 1,600 separate readings. A second template matcher uses hand-designed features. Both share the reference font and training source, so their errors can be correlated.</p>
    <p>We ranked {summary.designs} settings by trained reader log loss plus a penalty for large geometric changes. Qwen log loss on a subset of development fields was added for the best eight. D01 uses {period}× Inter period scale, {gap} extra period advance, {tracking} extra digit advance, {Math.round(100*mix)}% digit weight interpolation, {scale}× sign scale and {thickness}× minus thickness. Advances are in font units. This is an experimental design.</p>
  </>
}
