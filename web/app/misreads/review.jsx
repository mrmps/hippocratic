'use client'
import {useState} from 'react'
import {Heading} from '../../generated/base/heading'
import {Link} from '../../generated/base/link'
import {Input} from '../../generated/base/input'
import {Button} from '../../generated/base/button'
import {Table,TableHeader,TableHead,TableBody,TableRow,TableCell} from '../../generated/base/table'

const normalize=s=>s.replaceAll('−','-')
const equal=(a,b)=>normalize(a)===normalize(b)
const malformed=v=>v.includes('</think>')||!v
const usable=(r,i)=>Object.values(r.fonts).every(outputs=>!malformed(outputs[i+1]))
const other=(r,v)=>Boolean(r.alt)&&equal(r.alt,v)
const labels={Physician:'Physician reports',Mechanism:'Simulated pump',Transfer:'Other evidence',Medication:'Medication controls'}
const styles={clear:'Clear',small:'Small',distance:'Distance blur',bold:'Small bold'}

function counts(rows,font,clean=false){
  let exact=0,match=0,swap=0,n=0
  for(const r of rows)for(const [i,v] of r.fonts[font].slice(1).entries()){
    if(clean&&!usable(r,i))continue
    n++
    exact+=Number(v===r.text)
    match+=Number(equal(v,r.text))
    swap+=Number(other(r,v))
  }
  return {exact,match,swap,n}
}

function Results({rows,fonts,names}){
  const groups=[
    ['Physician · reported direction',rows.filter(r=>r.group==='Physician'&&r.side==='A')],
    ['Physician · reverse controls',rows.filter(r=>r.group==='Physician'&&r.side==='B')],
    ...['Reduced','Uniform'].map(layout=>['Pump · '+(layout==='Reduced'?'65% fractional digits':'equal-size digits'),rows.filter(r=>r.group==='Mechanism'&&r.layout===layout)]),
    ['Other evidence · both directions',rows.filter(r=>r.group==='Transfer')],
    ['Medication controls',rows.filter(r=>r.group==='Medication')],
    ['All · matched valid reads',rows,true]
  ]
  return <>
    <Table containerProps={{className:'stats outcomeGrid'}} aria-label="Independent results">
      <TableHeader><TableRow><TableHead>Evaluation set</TableHead>
        {fonts.map(font=><TableHead key={font}>{names[font]}</TableHead>)}
      </TableRow></TableHeader>
      <TableBody>{groups.map(([title,sample,clean])=><TableRow key={title}>
        <TableHead>{title}</TableHead>
        {fonts.map(font=>{
          const {match,n,swap}=counts(sample,font,clean)
          return <TableCell key={font} data-face={names[font]}><strong>{match} / {n}</strong>{sample[0].alt&&<span className={swap?'swap':''}> · {swap} swaps</span>}</TableCell>
        })}
      </TableRow>)}</TableBody>
    </Table>
    <p>The final row excludes the same 0.8B ribavirin reading for all fonts because two responses contained a model control tag. All other rows preserve every attempt. Correct readings / attempts · A swap means the reader returned the other member of the pair. We count a keyboard hyphen and mathematical minus as equivalent. All other characters must match. Strict matches across all rows {fonts.map(font=><span key={font}> · {names[font]} {counts(rows,font).exact}/{rows.length*2}</span>)}.</p>
  </>
}

const surroundings={
  lens:['box','INTRAOCULAR LENS','Power and model','Sterile · Single use'],
  printout:['sheet','IOL calculation','Target refraction','Surgical planning'],
  troponin:['chart','Chemistry','Troponin','Result · Final'],
  pump:['monitor','Channel A','Infusion rate','Running'],
  chart:['chart','Medication orders','Medication','Order details'],
  label:['box','Product label','Specification','Verify before use'],
  meter:['monitor','Meter','Reading','History']
}

function Field({r,setting,title,token}){
  const kind=r.group==='Mechanism'?'pump':r.group==='Medication'?'chart':
    ['concentration','wrap','trailing','programming','meter'].includes(r.key)?'meter':
    ['connector','hip','damage','phenytoin'].includes(r.key)?'label':r.key
  const [type,header,field,footer]=surroundings[kind]||['sheet','Clinical record',setting,'Review']
  return <div className={'context '+type}>
    <div>{header}</div>
    <small>{['label','meter'].includes(kind)?setting:field}</small>
    <img width="256" height="64" loading="lazy" alt={title+' · '+setting+' model input'} src={'/misreads/'+token+'.png'}/>
    <small>{footer}</small>
  </div>
}

function Readout({r,font,title,candidate,setting}){
  const [token,...reads]=r.fonts[font]
  const style={fontFamily:font===candidate?'Trial':font,fontWeight:r.cond==='bold'?700:400}
  return <TableCell data-pixels={token}>
    <div className="fontName">{title}</div>
    <div className="sample" style={style}>{r.text}</div>
    <Field token={token} title={title} r={r} setting={setting}/>
    {reads.map((v,i)=><div key={i} className="reading" data-confusion={other(r,v)}>
      <small>{i?'2B':'0.8B'}</small><code>{v||'(empty)'}</code>
      <span className={equal(v,r.text)?'':'swap'}>{malformed(v)?'Invalid':/[А-Яа-я]/.test(v)?'Cyrillic':v===r.text?'Exact':equal(v,r.text)?'Sign variant':other(r,v)?'Swap':r.text.startsWith('<')&&v===r.text+'>'?'Added >':'Miss'}</span>
    </div>)}
  </TableCell>
}

export default function Review({report}){
  const {rows,candidate,cases,designs,params,parent,conditions}=report
  const fonts=['Inter','Nova',candidate,'Arial']
  const names={Inter:'Inter',Nova:'Hippocratic Nova',[candidate]:'Hippocratic trial '+candidate,Arial:'Arial'}
  const [query,setQuery]=useState('')
  const [active,setActive]=useState('All')
  const info=r=>cases[r.group==='Mechanism'?'pump':r.key]
  const wins=(r,a,b)=>r.fonts[a].slice(1).some((v,i)=>usable(r,i)&&equal(v,r.text)&&!equal(r.fonts[b][i+1],r.text))
  const filters={
    All:()=>true,...Object.fromEntries(Object.keys(labels).map(k=>[labels[k],r=>r.group===k])),
    'Trial wins':r=>wins(r,candidate,'Inter'),
    'Trial losses':r=>wins(r,'Inter',candidate),
    'Model artifacts':r=>fonts.some(f=>r.fonts[f].slice(1).some(v=>malformed(v)||/[А-Яа-я]/.test(v)||v.endsWith('>')&&r.text.startsWith('<'))),
    Swaps:r=>fonts.some(f=>r.fonts[f].slice(1).some(v=>other(r,v))),
    'Any miss':r=>fonts.some(f=>r.fonts[f].slice(1).some(v=>!equal(v,r.text)))
  }
  const shown=rows.filter(r=>filters[active](r)&&[r.text,r.alt,r.key,r.layout,r.cond,...Object.values(info(r)||{})].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
  return <>
    <Results rows={rows} fonts={fonts} names={names}/>
    <p><strong>Nova remains the release candidate.</strong> No font produced the designated swap on the three physician pairs. The trial adds 0.31 px of space per digit at 16 px. Its one extra match over Nova came from a blood-gas label where the models mixed Latin and Cyrillic letters. That lead disappeared on replay.</p>
    {report.replay&&<p>We replayed all three physician pairs and every comparison with a miss in any font. Shrinking content by 6.25% and reversing input order changed {report.replay.flips} of {report.replay.readings} judgments on that selected subset. The separate fit check flagged {report.fit?.flagged} previously scored layouts out of 582.</p>}
    <Heading level={2} size="xl">Compare every reading</Heading>
    <p>One row per field and condition. Each font shows live type above the exact zoomed input. The frame is illustrative. Wins and losses compare the trial with Inter on the same reader. A row can contain both. The model artifacts filter shows extra brackets, unexpected Cyrillic letters and invalid responses.</p>
    <div className="filters">
      <div className="search"><Input aria-label="Search misreadings" placeholder="Search text, source or setting" value={query} onChange={e=>setQuery(e.target.value)}/></div>
      {Object.keys(filters).map(label=><Button key={label} size="sm" variant={active===label?'default':'outline'} aria-pressed={active===label} onClick={()=>setActive(label)}>{label}</Button>)}
    </div>
    <p aria-live="polite">{shown.length} of {rows.length} comparisons</p>
    <Table containerProps={{className:'comparison'}} aria-label="All model readings">
      <TableHeader><TableRow><TableHead>Ground truth</TableHead>{fonts.map(f=><TableHead key={f}>{names[f]}</TableHead>)}</TableRow></TableHeader>
      <TableBody>{shown.map(r=>{
        const c=info(r)
        const [size,blur,weight]=conditions[r.cond]
        return <TableRow key={[r.key,r.side,r.cond,r.layout].join('/')}>
          <TableHead>
            <strong>{c?.setting||'Medication name'}</strong>
            <small>{styles[r.cond]} · {size}px · σ {blur}px · {weight}</small>
            {r.group==='Mechanism'&&<small>{r.layout==='Reduced'?'65% fractional digits':'Equal-size digits'}</small>}
            <div className="truth">
              <div><small>Shown</small><b>{r.text}</b></div>
              {r.alt&&<div><small>Confusable with</small><b>{r.alt}</b></div>}
            </div>
            <div className="evidence">
              {c&&<><p>{c.note}</p><Link href={c.source} target="_blank" rel="noreferrer">{c.role}</Link></>}
              <small>{labels[r.group]}{r.side==='B'?' · Reverse control':''}</small>
            </div>
          </TableHead>
          {fonts.map(f=><Readout key={f} r={r} font={f} title={names[f]} candidate={candidate} setting={c?.setting||'Medication name'}/>)}
        </TableRow>
      })}</TableBody>
    </Table>
    <Heading level={2} size="xl">Design search</Heading>
    <p>We tuned digits on six simulated pump pairs and two nonphysician reports. We then tuned signs on six separate pairs. Each swap costs five points and any other miss costs one. The lowest cost advances. We held the physician pairs and 12 new pump pairs out of this search. Medication controls reuse 50 familiar names. The reverse direction is always a control.</p>
    <p>{designs.filter(d=>!['Inter','Arial','Nova'].includes(d.name)).length} designs · {parent} with {candidate} signs · {params[0]}× Inter period · {params[1]} extra period width and {params[2]} extra digit width in font units · {Math.round(100*params[3])}% toward the next digit weight · {params[4]}× sign scale · {params[5]}× minus thickness. Research trial only.</p>
    <p>In the sign round the smaller reader sometimes completed a string like <code>&lt;19.000</code> with a closing angle bracket. All six designs tied, with {report.checks['signs bracket completions']} such outputs across them. These remain transcription misses. No sign change advanced.</p>
    <p>Three blinded AI reviews of the <Link href="/misreads/blind-1.png">same type specimen</Link> scored the trial and Nova equally for aesthetics, spacing and legibility. These related judgments are qualitative. The screenshot key and raw scores are in the evidence archive.</p>
    <p>Each stage uses the same targets for every design within that stage. Sign trials change only the selected numeric design’s operators. Ties go to the earliest design ID.</p>
    <Table containerProps={{className:'stats'}} aria-label="Design search">
      <TableHeader><TableRow>{['Round','Font','Readings','All misses','Swaps','Cost'].map(t=><TableHead key={t}>{t}</TableHead>)}</TableRow></TableHeader>
      <TableBody>{designs.map(d=><TableRow key={d.name} data-active={d.name===candidate||d.name===parent}>
        <TableHead>{d.stage}</TableHead><TableCell>{names[d.name]||d.name}</TableCell>
        {[d.n,d.misses,d.substitutions,d.cost].map((v,i)=><TableCell key={i}>{v}</TableCell>)}
      </TableRow>)}</TableBody>
    </Table>
    <Heading level={2} size="xl">Development sources and exclusions</Heading>
    <p>A targeted screen of 2,104 device reports yielded 1,861 complete responses and 243 partial responses. The three central FDA accounts were complete. Some medication and surgical sources came from a separate literature search. Counts are sampling records, not incidence estimates.</p>
    {Object.values(cases).filter(c=>['Excluded','Development','Sign development'].includes(c.group)).map(c=><p key={c.id}><Link href={c.source}>{c.role} · {c.setting}</Link> · {c.group} · {c.note}</p>)}
  </>
}
