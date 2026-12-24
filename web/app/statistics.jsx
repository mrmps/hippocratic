import {readFile} from 'node:fs/promises'
import {Heading} from '../generated/base/heading'
import {Link} from '../generated/base/link'
import {Table,TableHeader,TableHead,TableBody,TableRow,TableCell} from '../generated/base/table'
import {names,available,measure} from './metrics'

const percent=value=>(100*value).toFixed(1)+'%'
const delta=n=>n>0?'+'+n:String(n)
function Grid({label,columns,entries}) {
  return <Table aria-label={label} containerProps={{className:'stats'}}>
    <TableHeader><TableRow>{columns.map(title=><TableHead key={title}>{title}</TableHead>)}</TableRow></TableHeader>
    <TableBody>{entries.map(([key,...values])=><TableRow key={key} data-active={key===names.Refined}>
      <TableHead>{key}</TableHead>{values.map((value,i)=><TableCell key={i}>{value}</TableCell>)}
    </TableRow>)}</TableBody>
  </Table>
}

function breakdown(rows,field,reference) {
  const groups=[...new Set(rows.map(r=>r[field]))]
  return groups.map(label=>{
    const group=rows.filter(r=>r[field]===label)
    const test=measure(group,'Refined',reference)
    const base=measure(group,reference,reference)
    return [label,group.length,percent(base.rate),percent(test.rate),test.win,test.loss,test.miss,test.other,test.win-test.loss]
  }).sort((a,b)=>b[8]-a[8]).map(row=>[...row.slice(0,-1),delta(row[8])])
}

function InputComparison({rows}) {
  const entries=['0.8B','2B'].map((model,i)=>{
    let total=0,scene=0,crop=0,gained=0,lost=0
    for(const row of rows)for(const read of Object.values(row.reads)) {
      const before=read.original[i]===row.text
      const after=read.outputs[i]===row.text
      total++
      if(before)scene++
      if(after)crop++
      if(!before&&after)gained++
      if(before&&!after)lost++
    }
    return [model,total,percent(scene/total),percent(crop/total),gained,lost,delta(gained-lost)]
  })
  return <>
    <Heading>What changed when we isolated the text?</Heading>
    <p>Each comparison uses the same scene and font. Cropping also changes text size, prompting and how paired labels are joined. A gain can have several causes.</p>
    <Grid label="Input comparison" columns={['Model','Readings','Full scene','Target only','Fixed','New misses','Net']} entries={entries}/>
    <p>For the glucose meter, compare <Link href="/?q=31.4&input=scene">the original clock reading</Link> with <Link href="/?q=31.4">the isolated value</Link>.</p>
  </>
}

async function Trials() {
  const report=JSON.parse(await readFile('../vision/refine-results.json','utf8'))
  const judge=JSON.parse(await readFile('../vision/aesthetic-judge.json','utf8'))
  return <section className="trial">
    <Heading>Original full-scene design search</Heading>
    <p>These historical scores include field selection errors. Juniper raised the lowercase x-height by 3%, adjusted the dots on i and j, and changed the foot of lowercase l. Its three held-out fixes were carbidopa, amlodipine and Risperdal, all on medication administration screens. Inter still led on the held-out set.</p>
    <p>Each writing case has equal weight. We excluded synthetic identifiers and the four arrow placements. The search used 437 placements. Only the selected new variant was tested on the remaining 142.</p>
    <div className="formula">Reward = case accuracy (%) − 0.5 × (10 − visual score) − 2 × newly clipped placements</div>
    <p>One blind GPT-6 review scored 12 masked specimens. Form, spacing and small-size recognition each contribute 25%, hierarchy 15% and fit 10%. A score below 7 disqualifies a design. Small differences are uncertain.</p>
      <Grid label="Candidate reward" columns={['Variant','Blind ID','Visual / 10','Search case avg','New clips','Reward','Held case avg','Held wins','Held losses']}
        entries={[...report.candidates].sort((a,b)=>b.search.reward-a.search.reward).map(c=>[
          c.name===report.winner?c.name+' · finalist':names[c.name]||c.name,c.blind,c.aesthetic.toFixed(2),
          c.search.accuracy.toFixed(2)+'%',c.search.newClips,c.search.reward.toFixed(2),
          c.held?c.held.accuracy.toFixed(2)+'%':'—',c.held?.wins??'—',c.held?.losses??'—'])}/>
      <p>Wins and losses above are individual model readings relative to Hippocratic Clinical. Hippocratic Refined is the experimental finalist, {report.winner}.</p>
    <p>Inspect the masked specimens {['A–D','E–H','I–L'].map((group,i)=><Link key={group} href={'/blind-'+(i+1)+'.png'} external>{group} </Link>)} · <Link href="/search.csv.gz" download>Search readings ↓</Link></p>
    <Grid label="Blind aesthetic review" columns={['Blind ID','Form','Spacing','Recognition','Hierarchy','Fit','Score','Judge notes']}
      entries={Object.entries(judge.reviews).map(([id,r])=>[id,...r.ratings,judge.scores[id].toFixed(2),r.note])}/>
  </section>
}

export default async function Statistics({rows:all,cropped}) {
  const rows=all.filter(r=>!r.excluded)
  const mode=cropped?'':'&input=scene'
  const fonts=available(rows,false)
  const reference=fonts.includes('Arial')?'Arial':'Base'
  const held=rows.filter(r=>r.held)
  const nonArrow=rows.filter(r=>!/[↑↓]/.test(r.text))
  const rank=fonts.map(f=>({f,...measure(rows,f,reference)})).sort((a,b)=>b.rate-a.rate)
  const clinical=rank.find(r=>r.f==='Refined')
  const bestHeld=fonts.map(f=>({f,...measure(held,f,reference)})).sort((a,b)=>b.rate-a.rate)[0]
  const columns=['Placements',names[reference],'Refined','Wins','Losses','Both wrong','Alternate','Net']
  return <>
    <p>{fonts.length} fonts · {new Set(rows.map(r=>r.id)).size} source-linked cases · {rows.length} scored placements · 18 simulated settings · 2 model sizes. Synthetic identifier tests are excluded. {cropped&&'One additional placement truncated both drug names in all fonts and is unscored.'}</p>
    <div className="findings">
      <div>Highest exact rate<b>{names[rank[0].f]}</b>{percent(rank[0].rate)} · {rank[0].hit} of {rank[0].total}</div>
      <div>Highest held-out rate<b>{names[bestHeld.f]}</b>{percent(bestHeld.rate)} · {bestHeld.hit} of {bestHeld.total}</div>
      <div>Refined vs {names[reference]}<b>{delta(clinical.win-clinical.loss)} exact readings</b>{clinical.win} wins · {clinical.loss} losses</div>
    </div>
    <p>{cropped&&<><Link href="/?review=character">Inspect one-character splits</Link> · </>}<Link href={"/?review=alternate"+mode}>See exact mix-ups</Link> · {!cropped&&<><Link href="/?review=held-wins">See the three held-out fixes vs Clinical</Link> · </>}<Link href={"/?review=loss"+mode}>Inspect every regression vs Arial</Link></p>
    <Heading>All clinical readings</Heading>
    <p>Wins and losses compare each font with {names[reference]} on the same placement and model. Case average weights every case equally. Held out refers to the design split. Alternate counts exact substitutions of the listed confusion on single-target tasks.</p>
    <Grid label="All fonts" columns={['Font','Exact','Rate','0.8B','2B','Case average','Held out','No arrows','Wins','Losses','Both wrong','Alternate']}
      entries={rank.map(r=>[names[r.f],r.hit+' / '+r.total,percent(r.rate),...r.models.map((n,i)=>n+' / '+r.counts[i]),
        percent(r.macro),percent(measure(held,r.f,reference).rate),percent(measure(nonArrow,r.f,reference).rate),
        r.win,r.loss,r.miss,r.other])}/>
    {cropped&&<InputComparison rows={rows}/>}
    <Heading>Reading errors and formatting</Heading>
    {cropped?<><p>Each box was transcribed independently. Separators between boxes were added after inference. A dropped decimal means the only edit was removing a period.</p>
    <Grid label="Error types" columns={['Font','Strict misses','Dropped decimal','Other misses']}
      entries={rank.map(r=>[names[r.f],r.total-r.hit,r.lostPoint,r.total-r.hit-r.lostPoint])}/></>:<><p>Separator only means both label strings are correct, in order, with different whitespace or a vertical bar between them. The strict score counts these as errors. A dropped decimal means the only edit was removing a period.</p>
    <Grid label="Error types" columns={['Font','Strict misses','Separator only','Dropped decimal','Other misses','Accepting separators']}
      entries={[...rank].sort((a,b)=>(b.hit+b.format)-(a.hit+a.format)).map(r=>[names[r.f],r.total-r.hit,r.format,r.lostPoint,r.total-r.hit-r.format-r.lostPoint,percent((r.hit+r.format)/r.total)])}/></>}
    <p>The reference set covers local desktop, print and mobile typefaces. Arial and Verdana appear in <Link external href="https://www.afb.org/blindness-and-low-vision/your-rights/rx-label-enable-campaign/guidelines-prescription-labeling">AFB prescription label guidance</Link>. No single Epic configuration is assumed. Capture sheets can differ slightly in rasterization. Some fonts use Liberation Sans for unsupported symbols.</p>
    <Heading>Hippocratic Refined by setting</Heading>
    <Grid label="By setting" columns={['Setting',...columns]} entries={breakdown(rows,'place',reference)}/>
    <Heading>Hippocratic Refined by writing category</Heading>
    <Grid label="By writing" columns={['Writing',...columns]} entries={breakdown(rows,'kind',reference)}/>
    {!cropped&&<Trials/>}
    {cropped&&<p>The font was optimized using whole scenes. <Link href="/?view=stats&input=scene">Original design search and aesthetic review</Link></p>}
  </>
}
