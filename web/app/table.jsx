'use client'
import {useState} from 'react'
import {Button} from '@base-ui/react/button'

const fonts = ['Hippocratic','Signals','Clinical','Inter','Geist','Source']
const name = f => f === 'Source' ? 'Source Sans 3' : f
const places = {chart:'Chart',mar:'Medication record',paper:'Paper order',fax:'Fax'}
const labels = {all:'All rows',win:'Wins',loss:'Regressions',miss:'Both wrong'}

function difference(value,truth) {
  if (!value) return '(empty)'
  if (value===truth) return value
  let start=0,end=value.length,limit=truth.length
  while(start<end && value[start]===truth[start]) start++
  while(end>start && limit>start && value[end-1]===truth[limit-1]) {end--;limit--}
  return <>{value.slice(0,start)}<mark>{value.slice(start,end)}</mark>{value.slice(end)}</>
}

function Scene({read,label}) {
  const src='/scenes/'+read.hash+'.webp'
  const [x,y,w,h]=read.box||[]
  return <>
    <div className="scene">
      <img loading="lazy" src={src} width="320" height="160" alt={label}/>
      {read.box && <i style={{left:(x-4)/3.2+'%',top:(y-2)/1.6+'%',width:(w+8)/3.2+'%',height:(h+4)/1.6+'%'}}/>}
    </div>
    {read.box && <div className="zoom"><img alt="" loading="lazy" src={src} width="960" height="480"
      style={{left:-(x+w/2)*3,top:-(y+h/2)*3}}/></div>}
  </>
}

export default function Table({rows}) {
  const [reference,setReference]=useState('Hippocratic')
  const [source,setSource]=useState('new')
  const [filter,setFilter]=useState('all')
  const active=rows.filter(row=>row.id.startsWith('trend-')===(source==='new'))
  const totals=fonts.map(f=>active.reduce(([hit,count],r)=>{
    const values=r.reads[f]?.outputs.filter(x=>typeof x==='string')||[]
    return [hit+values.filter(x=>x===r.text).length,count+values.length]
  },[0,0]))
  const counts={all:active.length,win:0,loss:0,miss:0}
  const shown=active.map(row=>{
    const states=[0,1].map(i=>{
      const a=row.reads[reference]?.outputs[i], b=row.reads.Signals?.outputs[i]
      if(a==null||b==null)return null
      const state=b===row.text?(a===row.text?'exact':'win'):(a===row.text?'loss':'miss')
      if(state!=='exact') counts[state]++
      return state
    })
    return {...row,states}
  }).filter(row=>filter==='all'||row.states.includes(filter))
  return <>
    <section>
      <select aria-label="Test set" value={source} onChange={e=>{setSource(e.target.value);setFilter('all')}}>
        <option value="new">128 new placements</option><option value="original">4 original placements</option>
      </select>
      <label>Signals vs <select value={reference} onChange={e=>{setReference(e.target.value);setFilter('all')}}>
        {fonts.filter(f=>f!=='Signals').map(f=><option key={f} value={f}>{name(f)}</option>)}
      </select></label>
      <div className="filters">{Object.entries(labels).map(([f,label])=>
        <Button key={f} aria-pressed={f===filter} onClick={()=>setFilter(f)}>{label} <span>{counts[f]}</span></Button>)}</div>
    </section>
    <p role="status">{shown.length} rows · Results count each model separately{totals.some(([,n])=>n<2*active.length)&&' · Missing readings excluded'}</p>
    <table><thead><tr><th>Ground truth<small>Exact reads per font</small></th>
      {fonts.map((f,i)=>{
        const [hit,count]=totals[i]
        return <th key={f}>{name(f)}<small>{count?((100*hit/count).toFixed(1)+'% · '+hit+' / '+count):'Unavailable'}</small>
          <div className="track"><div style={{width:(count?100*hit/count:0)+'%'}}/></div></th>
      })}
    </tr></thead><tbody>
      {shown.map(({key,text,setting,reads,states})=><tr key={key}>
        <th scope="row"><small>Ground truth</small><b>{text}</b>{text.startsWith('↑')?'Up':'Down'} · {places[setting]}</th>
        {fonts.map((f,i)=>{
          const read=reads[f]
          return <td key={f}><strong>{name(f)} · {totals[i].join(' / ')}</strong>
            <div className="sample" style={{fontFamily:f}}>{text}</div>
            {read?<><Scene read={read} label={name(f)+' · '+places[setting]+' · '+text}/>
              {read.outputs.map((value,j)=>{
                const verdict=value==null?'Missing':f==='Signals'&&states[j]==='win'?'Win':f==='Signals'&&states[j]==='loss'?'Loss':value===text?'Exact':'Wrong'
                return <div className="reading" key={j}><small>{j?'2B':'0.8B'}</small><code>{difference(value,text)}</code><span data-verdict={verdict}>{verdict}</span></div>
              })}</>:<small>Reading unavailable</small>}
          </td>
        })}
      </tr>)}
    </tbody></table>
    {!shown.length && <p>No matching rows. <Button onClick={()=>setFilter('all')}>Show all rows</Button></p>}
  </>
}
