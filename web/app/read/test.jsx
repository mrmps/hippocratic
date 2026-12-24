'use client'

import {useEffect, useRef, useState} from 'react'
import {Button} from '../../generated/base/button'
import {ButtonGroup} from '../../generated/base/button-group'
import {Input} from '../../generated/base/input'
import {Link} from '../../generated/base/link'
import {Progress} from '../../generated/base/progress'
import {cue, makeDeck} from './protocol'
import Marker from './marker'
import Results from './results'
import styles from './test.module.css'

const storageKey = 'hippocratic.read.nova.1'

function Options({label, values, value, suffix, choose}) {
  return <div className={styles.option}>
    <b>{label}</b>
    <ButtonGroup aria-label={label}>
      {values.map(v => <Button key={v} variant={v===value?'default':'outline'}
        aria-pressed={value===v} onClick={()=>choose(v)}>{v} {suffix}</Button>)}
    </ButtonGroup>
  </div>
}

function Trial({trial, number, total, ms, onAnswer, onExit}) {
  const [step,setStep] = useState('loading')
  const [typed,setTyped] = useState('')
  const [confirm,setConfirm] = useState(false)
  const image=useRef(null), stage=useRef(null), timing=useRef(null), sent=useRef(false)
  useEffect(()=>{
    let active=true
    image.current.decode().then(()=>{if(active)setStep('ready')},()=>{if(active)setStep('error')})
    return ()=>{active=false}
  },[])
  useEffect(()=>{
    if(step!=='ready'||confirm)return
    function start(event) {
      if(event.code==='Space'&&!event.repeat&&event.target===document.body){
        event.preventDefault()
        setStep('cue')
      }
    }
    window.addEventListener('keydown',start)
    return ()=>window.removeEventListener('keydown',start)
  },[step,confirm])

  useEffect(()=>{
    if(step!=='cue')return
    const img=image.current, frame=stage.current
    const width=frame.getBoundingClientRect().width
    let id, cueTime, start, done=false
    function finish(end,reason) {
      if(done)return
      done=true
      img.style.visibility='hidden'
      cancelAnimationFrame(id)
      const exposureMs=start==null?0:Math.round((end-start)*10)/10
      if(!reason && Math.abs(exposureMs-ms)>40)reason='Timing drift'
      timing.current={width,exposureMs,interrupted:Boolean(reason),reason,end:performance.now()}
      setStep(reason?'interrupted':'answer')
    }
    function interrupt(){finish(performance.now(),'Window changed')}
    function tick(now) {
      if(document.hidden)return interrupt()
      if(cueTime==null)cueTime=now
      if(start==null && now-cueTime>=600){
        const r=frame.getBoundingClientRect()
        if(r.width!==width||r.top<0||r.bottom>window.innerHeight)return interrupt()
        img.style.visibility='visible'
        start=now
      } else if(start!=null && now-start>=ms-1){
        finish(now)
        return
      }
      id=requestAnimationFrame(tick)
    }
    document.addEventListener('visibilitychange',interrupt)
    window.addEventListener('blur',interrupt)
    window.addEventListener('resize',interrupt)
    window.addEventListener('scroll',interrupt)
    id=requestAnimationFrame(tick)
    return ()=>{
      cancelAnimationFrame(id)
      img.style.visibility='hidden'
      document.removeEventListener('visibilitychange',interrupt)
      window.removeEventListener('blur',interrupt)
      window.removeEventListener('resize',interrupt)
      window.removeEventListener('scroll',interrupt)
    }
  },[step,ms])

  function submit(value) {
    if(sent.current||!timing.current)return
    sent.current=true
    const {end,...captured}=timing.current
    onAnswer({...trial,...captured,typed:value,responseMs:Math.round(performance.now()-end)})
  }
  const answering=step==='answer'
  return <div className={styles.run}>
    <div className={styles.status}><span>Reading {number} of {total}</span><span>{ms} ms</span></div>
    <Progress aria-label="Test progress" value={100*(number-1)/total}/>
    <h1>{trial.place}</h1>
    <div ref={stage} className={styles.frame}>
      <img ref={image} className={styles.stimulus} draggable={false} alt="Clinical scene" src={trial.src}/>
      {['ready','cue'].includes(step)&&<Marker box={trial.cue}/>}
      {answering&&<div className={styles.mask} aria-hidden="true"/>}
    </div>
    <div className={styles.action}>
      {step==='loading'&&<p role="status">Preparing image…</p>}
      {step==='error'&&<p role="alert">The image could not load. Exit and try again.</p>}
      {step==='ready'&&<><p>Focus on the orange box. Press Space or tap below.</p><Button onClick={()=>setStep('cue')}>Show image</Button></>}
      {step==='cue'&&<p>Keep looking at the box.</p>}
      {step==='interrupted'&&<>
        <p role="status">The display was interrupted. This pair will be excluded.</p>
        <Button onClick={()=>submit('')}>Continue</Button>
      </>}
      {answering&&<form autoComplete="off" onSubmit={event=>{event.preventDefault(); if(typed.trim())submit(typed)}}>
        <label htmlFor="response">What did you see?</label>
        <Input id="response" autoFocus autoCapitalize="none" autoCorrect="off" spellCheck={false} autoComplete="off"
          maxLength={100} value={typed} onChange={e=>setTyped(e.target.value)}/>
        <div className={styles.actions}>
          <Button type="button" variant="outline" onClick={()=>submit('')}>I missed it</Button>
          <Button type="submit" disabled={!typed.trim()}>Submit</Button>
        </div>
      </form>}
    </div>
    {step!=='cue'&&(confirm?<div className={styles.actions}>
      <Button variant="outline" onClick={()=>setConfirm(false)}>Keep going</Button>
      <Button variant="destructive" onClick={onExit}>Discard test</Button>
    </div>:<Button variant="ghost" onClick={()=>setConfirm(true)}>Exit test</Button>)}
  </div>
}

export default function ReadingTest({pool,example}) {
  const [ms,setMs]=useState(350), [count,setCount]=useState(12)
  const [run,setRun]=useState(null), [history,setHistory]=useState([])
  const [warning,setWarning]=useState(''), [clear,setClear]=useState(false)
  useEffect(()=>{
    try{
      const sessions=JSON.parse(localStorage.getItem(storageKey)||'[]')
      if(Array.isArray(sessions))setHistory(sessions.filter(s=>s?.finishedAt&&s.answers?.length))
    }catch{setWarning('Browser storage unavailable. Download your results before leaving.')}
  },[])
  function save(items){
    setHistory(items)
    try{localStorage.setItem(storageKey,JSON.stringify(items))}
    catch{setWarning('Could not save to this browser. Download your results before leaving.')}
  }
  function begin(){
    const deck=makeDeck(pool,count,history)
    setClear(false)
    setRun({protocolVersion:1,novaVersion:'0.400 V32',id:crypto.randomUUID(),startedAt:Date.now(),ms,deck,answers:[]})
    window.scrollTo(0,0)
  }
  function answer(entry){
    const answers=[...run.answers,entry]
    const previous=answers.find(a=>a!==entry&&a.key===entry.key)
    if(previous&&Math.abs(previous.width-entry.width)>1){
      entry.interrupted=true
      entry.reason='Display width changed between presentations'
    }
    if(answers.length===run.deck.length){
      const {deck,...session}=run
      const completed={...session,answers,finishedAt:Date.now()}
      save([completed,...history].slice(0,20))
      setRun(completed)
    } else setRun({...run,answers})
    window.scrollTo(0,0)
  }
  function reset(){setRun(null);window.scrollTo(0,0)}
  if(run&&!run.finishedAt)return <main className={styles.shell}><Trial key={run.answers.length}
    trial={run.deck[run.answers.length]} ms={run.ms} number={run.answers.length+1} total={run.deck.length}
    onAnswer={answer} onExit={reset}/></main>
  return <main className={styles.shell}>
    <nav><strong>Hippocratic</strong><Link href="/">Clinical cases</Link><Link href="/?view=stats">Model results</Link></nav>
    {warning&&<p role="alert">{warning}</p>}
    {run?<Results history={history} session={run} onNew={reset}/>:<div className={styles.setup}>
      <h1>Blind reading test</h1>
      <p>See how accurately you read Hippocratic Nova and Inter at a glance. The fonts stay hidden until the end.</p>
      <div className={styles.example}>
        <div className={styles.frame}><img src={example.Inter.src} alt="Example clinical rendering"/><Marker box={cue(example)}/></div>
        <div><b>Read only the boxed text</b><p>In this example, type <strong>{example.text}</strong>. Match capitalization, punctuation and spaces. Ignore everything outside the box.</p></div>
      </div>
      <Options label="Flash duration" values={[200,350,500,800]} value={ms} suffix="ms" choose={setMs}/>
      <Options label="Session length" values={[6,12,24]} value={count} suffix="pairs" choose={setCount}/>
      <p>{count*2} flashes · Each scene appears twice, once in each font. The order is randomized. Take as long as you need to type.</p>
      <Button onClick={begin}>Start test</Button>
      <p className={styles.note}>Simulated scenes based on clinical reports. Keep the window size fixed. The last 20 completed tests stay in this browser. Only type text from the images.</p>
      {history.length>0&&<div className={styles.history}>
        <h2>Previous tests</h2>
        {history.map(s=><button key={s.id} onClick={()=>{setRun(s);window.scrollTo(0,0)}}>
          {new Date(s.finishedAt).toLocaleString()} · {s.answers.length} flashes · {s.ms} ms <b>Review</b>
        </button>)}
        {clear?<div className={styles.actions}>
          <Button variant="outline" onClick={()=>setClear(false)}>Cancel</Button>
          <Button variant="destructive" onClick={()=>{save([]);setClear(false)}}>Delete saved results</Button>
        </div>:<Button variant="ghost" onClick={()=>setClear(true)}>Clear history</Button>}
      </div>}
    </div>}
  </main>
}
