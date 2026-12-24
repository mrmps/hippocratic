'use client'

import {useState} from 'react'
import {Badge} from '../../generated/base/badge'
import {Button} from '../../generated/base/button'
import {Heading} from '../../generated/base/heading'
import {Table,TableHeader,TableHead,TableBody,TableRow,TableCell} from '../../generated/base/table'
import {names} from '../metrics'
import {correct} from './protocol'
import Marker from './marker'
import layout from './test.module.css'
import styles from './results.module.css'

const labels={all:'All pairs',win:'Nova wins',loss:'Nova losses',miss:'Both missed',exact:'Both correct',excluded:'Excluded'}
const tones={win:'success',loss:'destructive',miss:'warning',exact:'secondary',excluded:'outline'}
const rate=(hits,n)=>n?(100*hits/n).toFixed(hits===n||!hits?0:1)+'%':'—'

function pairAnswers(answers){
  const groups=new Map()
  for(const [index,answer] of answers.entries()){
    if(!groups.has(answer.key))groups.set(answer.key,{first:answer})
    groups.get(answer.key)[answer.font]={...answer,trial:index+1,hit:correct(answer)}
  }
  return [...groups.values()].map(pair=>{
    const {Inter,Nova}=pair
    const excluded=!Inter||!Nova||Inter.interrupted||Nova.interrupted||Inter.src===Nova.src
    const result=excluded?'excluded':Nova.hit?(Inter.hit?'exact':'win'):(Inter.hit?'loss':'miss')
    return {...pair,result}
  })
}

function matchingTests(history,session){
  const width=session.answers[0].width
  const seen=new Set(), cases=new Set(), pairs=[]
  let tests=0, repeated=0
  for(const run of [...history].reverse()){
    const matches=run.ms===session.ms && run.protocolVersion===session.protocolVersion &&
      run.novaVersion===session.novaVersion && run.answers.every(a=>a.width===width)
    if(matches)tests++
    for(const pair of pairAnswers(run.answers)){
      const {text,id,seenBefore}=pair.first
      const label=text.toLowerCase()
      if(matches){
        if(seenBefore||seen.has(label)||cases.has(id))repeated++
        else pairs.push({...pair,sessionId:run.id,finishedAt:run.finishedAt})
      }
      seen.add(label)
      cases.add(id)
    }
  }
  return {id:'combined-'+session.id,tests,repeated,pairs,width,ms:session.ms,
    protocolVersion:session.protocolVersion,novaVersion:session.novaVersion}
}

function count(pairs,result){
  return pairs.filter(pair=>pair.result===result).length
}

function Breakdown({pairs,field,title}){
  const groups=[...new Set(pairs.map(pair=>pair.first[field]))].sort()
  return <div>
    <Heading level={3}>{title}</Heading>
    <Table aria-label={title}>
      <TableHeader><TableRow>
        <TableHead>{field==='kind'?'Writing':'Setting'}</TableHead>
        <TableHead>{names.Inter}</TableHead><TableHead>{names.Nova}</TableHead>
        <TableHead>Wins</TableHead><TableHead>Losses</TableHead>
      </TableRow></TableHeader>
      <TableBody>{groups.map(label=>{
        const group=pairs.filter(pair=>pair.first[field]===label)
        return <TableRow key={label}>
          <TableHead scope="row">{label}</TableHead>
          {['Inter','Nova'].map(font=><TableCell key={font}>{group.filter(p=>p[font].hit).length} / {group.length}</TableCell>)}
          <TableCell>{count(group,'win')}</TableCell><TableCell>{count(group,'loss')}</TableCell>
        </TableRow>
      })}</TableBody>
    </Table>
  </div>
}

function Reading({answer}){
  if(!answer)return <div>Missing trial</div>
  const [x,y,w,h]=answer.box
  return <div className={styles.answer}>
    <div className={styles.line}><strong>{names[answer.font]}</strong>
      <small>Trial {answer.trial}</small></div>
    <div className={layout.frame}>
      <img src={answer.src} alt={answer.place+' in '+names[answer.font]}/>
      <Marker box={answer.cue}/>
    </div>
    <div className={styles.crop}>
      <svg role="img" aria-label={names[answer.font]+' · '+answer.text} viewBox={[x,y,w,h].join(' ')}
        style={{maxWidth:72*w/h}}>
        <image href={answer.src} width="320" height="160"/>
      </svg>
    </div>
    <div className={styles.line}>
      <code>{answer.typed||'Skipped'}</code>
      <Badge variant={answer.interrupted?'outline':answer.hit?'success':'warning'}>
        {answer.interrupted?'Interrupted':answer.hit?'Correct':'Miss'}
      </Badge>
    </div>
    {answer.reason&&<small>{answer.reason}</small>}
    <small>{Math.round(answer.exposureMs)} ms shown · {(answer.responseMs/1000).toFixed(2)} s to respond</small>
  </div>
}

function download(session){
  const data=JSON.stringify(session,null,2)
  const url=URL.createObjectURL(new Blob([data],{type:'application/json'}))
  const link=document.createElement('a')
  link.href=url
  link.download='hippocratic-'+session.id+'.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}

export default function Results({session,history,onNew}){
  const [filter,setFilter]=useState('all')
  const [combined,setCombined]=useState(false)
  const group=matchingTests(history,session)
  const pairs=combined?group.pairs:pairAnswers(session.answers)
  const scored=pairs.filter(pair=>pair.result!=='excluded')
  const shown=filter==='all'?pairs:pairs.filter(pair=>pair.result===filter)
  const wins=count(scored,'win'),losses=count(scored,'loss')
  return <div className={styles.results}>
    <div className={styles.line}>
      <Heading level={1} size="xl3">{combined?'Combined reading results':'Your reading results'}</Heading>
      <div className={styles.actions}>
        <Button variant="outline" onClick={()=>download(combined?group:session)}>Download JSON</Button>
        <Button onClick={onNew}>New test</Button>
      </div>
    </div>
    {group.tests>1&&session.answers.every(a=>a.width===group.width)&&
      <Button variant="outline" onClick={()=>{setCombined(!combined);setFilter('all')}}>
        {combined?'This test only':'Combine matching tests'}
      </Button>}
    {combined&&<p>{group.tests} saved tests at {group.width} px with the same font version and duration. Omitted {group.repeated} pairs with text or cases seen in earlier tests, even at other durations. Only combine tests from the same reader and display.</p>}
    <p>{scored.length} of {pairs.length} pairs scored · {session.ms} ms requested per trial · {pairs.length-scored.length} pairs excluded for interruptions, missing trials or identical images. Skips count as misses.</p>
    <div className={styles.summary}>
      {['Inter','Nova'].map(font=>{
        const hits=scored.filter(pair=>pair[font].hit).length
        const first=scored.filter(pair=>pair.first.font===font)
        const early=first.filter(pair=>pair[font].hit).length
        return <div key={font}>
          <strong>{names[font]}</strong>
          <div><b>{rate(hits,scored.length)}</b> {hits} / {scored.length} correct</div>
          <small>Seen first · {rate(early,first.length)} ({early} / {first.length})</small>
        </div>
      })}
      <div>
        <strong>Hippocratic Nova vs Inter</strong>
        <div><b>{scored.length?(wins>losses?'+':'')+(wins-losses):'—'}</b> net correct</div>
        <small>{wins} wins · {losses} losses · {scored.length-wins-losses} ties</small>
      </div>
    </div>
    <p>A win means you read the target correctly only in Hippocratic Nova. A loss means you read it correctly only in Inter. “Seen first” uses the first trial of each scored pair. Repeat exposure can help recall. These scores describe your selected readings only. Download the JSON to share your readings.</p>
    {scored.length>0&&<div className={styles.breakdowns}>
      <Breakdown pairs={scored} field="kind" title="By writing category"/>
      <Breakdown pairs={scored} field="place" title="By setting"/>
    </div>}
    <Heading>Review your readings</Heading>
    <p>Compare the original scenes and enlarged targets with what you typed.</p>
    <div className={styles.actions} role="group" aria-label="Filter pairs">
      {Object.entries(labels).map(([key,label])=>
        <Button key={key} size="sm" aria-pressed={filter===key} variant={filter===key?'default':'outline'}
          onClick={()=>setFilter(key)}>{label} {key==='all'?pairs.length:count(pairs,key)}</Button>)}
    </div>
    {!shown.length&&<p>No pairs in this group.</p>}
    {shown.map(({first,Inter,Nova,result,finishedAt})=><article key={first.key} className={styles.row}>
      <div className={styles.target}>
        <Badge variant={tones[result]}>{labels[result]}</Badge>
        <strong>{first.place}</strong>
        {Inter&&Nova&&Inter.src===Nova.src&&<small>Both images are identical.</small>}
        {combined&&<small>{new Date(finishedAt).toLocaleString()}</small>}
        <small>{first.kind} · Target</small>
        <code>{first.text}</code>
        {first.alternate&&<small>Possible confusion · {first.alternate}</small>}
      </div>
      <Reading answer={Inter}/><Reading answer={Nova}/>
    </article>)}
  </div>
}
