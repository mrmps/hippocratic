import {readFile} from 'node:fs/promises'
import {Heading} from '../generated/base/heading'
import {Link} from '../generated/base/link'
import {Table,TableHeader,TableHead,TableBody,TableRow,TableCell} from '../generated/base/table'
import {names,available,measure} from './metrics'

const percent=value=>(100*value).toFixed(1)+'%'
const delta=n=>n>0?'+'+n:String(n)
function Grid({label,columns,entries,highlight}) {
  return <Table aria-label={label} containerProps={{className:'stats'}}>
    <TableHeader><TableRow>{columns.map(title=><TableHead key={title}>{title}</TableHead>)}</TableRow></TableHeader>
    <TableBody>{entries.map(([key,...values])=><TableRow key={key} data-active={key===highlight}>
      <TableHead>{key}</TableHead>{values.map((value,i)=><TableCell key={i}>{value}</TableCell>)}
    </TableRow>)}</TableBody>
  </Table>
}

function breakdown(rows,field,reference,candidate) {
  const groups=[...new Set(rows.map(r=>r[field]))]
  return groups.map(label=>{
    const group=rows.filter(r=>r[field]===label)
    const test=measure(group,candidate,reference)
    const base=measure(group,reference,reference)
    return [label,group.length,percent(base.rate),percent(test.rate),test.win,test.loss,test.miss,test.other,test.win-test.loss]
  }).sort((a,b)=>b[8]-a[8]).map(row=>[...row.slice(0,-1),delta(row[8])])
}

function InputComparison({rows}) {
  const entries=['0.8B','2B'].map((model,i)=>{
    let total=0,scene=0,crop=0,gained=0,lost=0
    for(const row of rows)for(const read of Object.values(row.reads)) {
      if(!read.original)continue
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
    <p>Only fonts with both runs are included. Each comparison uses the same scene and font. Cropping also changes text size, prompting and how paired labels are joined. A gain can have several causes.</p>
    <Grid label="Input comparison" columns={['Model','Readings','Full scene','Target only','Fixed','New misses','Net']} entries={entries}/>
    <p>For the glucose meter, compare <Link href="/?q=31.4&input=scene">the original clock reading</Link> with <Link href="/?q=31.4">the isolated value</Link>.</p>
  </>
}

async function NovaResults({held,rows}) {
  const report=JSON.parse(await readFile('public/nova-results.json','utf8'))
  const [low,high]=report.heldBootstrap.percentile95Points
  const shared=rows.filter(r=>r.overlap).length
  const inter=measure(held,'Inter','Inter')
  const nova=measure(held,'Nova','Inter')
  const entries=['0.8B','2B'].map((model,i)=>[
    model,inter.counts[i],inter.models[i],nova.models[i],delta(nova.models[i]-inter.models[i])
  ])
  entries.push(['Both models',inter.total,inter.hit,nova.hit,delta(nova.hit-inter.hit)])
  return <>
    <Heading>Hippocratic Nova vs Inter on held-out text</Heading>
    <p><Link href="/HippocraticNova-0.400-rc1.zip" download>Download Nova 0.400 RC1 with all 142 held-out scenes</Link> · Includes fonts, installation notes, sources and model inputs. Human legibility remains untested.</p>
    <p><Link href="/?review=held">{held.length} placements</Link> across {new Set(held.map(row=>row.id)).size} cases. Both models read the isolated text. Each exact reading counts once.</p>
    <Grid label="Held-out readings" columns={['Model','Readings','Inter exact','Nova exact','Net']} entries={entries}/>
    <p><Link href="/?review=held-win">{nova.win} held-out wins</Link> · <Link href="/?review=held-loss">{nova.loss} held-out losses</Link> · <Link href="/nova-results.json">Design search results (JSON)</Link></p>
    <p>We set a target of four net fixes without new layout overflows. Nova {nova.hit-inter.hit>=4&&!report.results.all.newClips?'met':'missed'} that target. Resampling the held-out cases 10,000 times gives a 95% interval of {low.toFixed(1)} to {high.toFixed(1)} percentage points for Nova’s advantage. {low<=0&&high>=0&&'The interval includes zero.'}</p>
    {shared>0&&<p>The <Link href="/?review=search">design search</Link> excluded <Link href="/?review=overlap">{shared} additional placements</Link> from cases sharing text with the held-out set. They count toward overall results only.</p>}
  </>
}

async function AuditResults() {
  const [report,audit,padding,geometry]=await Promise.all(['nova-results','interlab/audit','interlab/padding','interlab/geometry'].map(async path=>
    JSON.parse(await readFile('public/'+path+'.json','utf8'))))
  const external=report.externalMedications
  const fields=audit.counts.clinical
  function summary(label,m) {
    return [label,m.readings,m.inter,m.exact,m.wins,m.losses,delta(m.exact-m.inter)]
  }
  return <>
    <Heading>Test quality</Heading>
    <p>All {geometry.scored.toLocaleString('en-US')} scored scenes passed the text and crop checks. The only truncated order was excluded for every font. <Link href="/?review=audit">Review flagged examples</Link> with small or noisy crops, truncation, or the same miss in at least 12 fonts.</p>
    <Grid label="Robustness checks" columns={['Evaluation','Readings per font','Inter exact','Nova exact','Wins','Losses','Net']} entries={[
      summary('Original holdout',report.results.held),summary('Same holdout, tighter crops',padding.scores),
      summary(external.drugNames+' additional drug names',external.overall)]}/>
    <p>The extra drug names are a synthetic check. Empty model tags preceded a correct Inter reading of “tobramycin” on a fax. Ignoring empty tags gives both fonts 939 of 962 exact readings.</p>
    <p>Removing two pixels of vertical padding on each edge changed {padding.changedVerdicts.Inter} Inter and {padding.changedVerdicts.Nova} Nova verdicts. In the <Link href="/?q=100%20UNITS%2FML">syringe example</Link>, both models missed the value in both fonts under tighter cropping. These checks used the locked finalist and do not replace the original score.</p>
    <p>Strict scoring counts {fields['equivalent math notation']} equivalent math expressions, {fields['whitespace only']} spacing differences and {fields['generation artifact']} malformed responses as misses across the 16 fonts. These can reflect output formatting. Repeated misses can reflect the model itself.</p>
    <p><Link href="/interlab/audit.csv.gz" download>All audited outputs</Link> · <Link href="/interlab/geometry.json">Crop checks</Link> · <Link href="/interlab/padding.csv" download>Padding comparison</Link> · <Link href="/interlab/medications.csv" download>Drug-name readings</Link></p>
  </>
}

async function NewStrings() {
  const [plan,results]=await Promise.all(['round5-plan','unseen'].map(async name=>
    JSON.parse(await readFile('public/confirmation/'+name+'.json','utf8'))))
  const label=name=>name==='V32'?names.Nova:name==='Inter'?name:'Trial '+name
  const finalist=results[plan.finalist]
  return <>
    <Heading>100 new synthetic strings</Heading>
    <p>After the release candidate was frozen, we tested eight more designs on the search set. {label(plan.finalist)} advanced to this separate check. The two models read 50 drug names, 30 measurements and 20 lab values in four layouts. We reused the same templates for every category as a typography stress test.</p>
    <Grid label="New strings" columns={['Font','Exact','Rate','Drug names','Measurements','Lab values','Wins','Losses']}
      entries={Object.entries(results).map(([font,{overall:m,categories:c}])=>[
        label(font),m.exact+' / '+m.readings,percent(m.exact/m.readings),
        ...[c.drug,c.measurement,c.lab].map(x=>x.exact+' / '+x.readings),
        font==='Inter'?'—':m.wins,font==='Inter'?'—':m.losses])}/>
    <p>The 2B model read all 400 fields correctly in every font. All 47 errors came from the 0.8B model, including three malformed responses. With Inter, it read “2.15 mIU/L” as “2.15 mlU/L” twice. With both Nova versions, it read “5.25 mL/h” as “5.25 mL/m” on the chart.</p>
    <p>{label(plan.finalist)} {finalist.passed?'met':'missed'} the target of 99% exact readings, a gain of at least 1.5 percentage points over Inter, a positive lower confidence bound and no new clipping. Resampling whole strings gives a 95% interval of {finalist.interval.percentile95Points.join(' to ')} percentage points for the difference.</p>
    <p><Link href="/confirmation/index.html">Compare all 400 renderings</Link> · <Link href="/confirmation/unseen.csv" download>All new readings</Link> · <Link href="/confirmation/round5-plan.json">Selection scores</Link> · <Link href="/confirmation/round5-audit.csv.gz" download>Output audit</Link></p>
  </>
}

async function NovaTrials() {
  const report=JSON.parse(await readFile('public/nova-results.json','utf8'))
  const rounds=await Promise.all(report.rounds.map(async (_,i)=>
    JSON.parse(await readFile('public/interlab/round'+(i+1)+'.json','utf8'))))
  function specimen(round,name) {
    const judge=rounds[round-1]
    const codes=Object.keys(judge.order)
    const code=codes.find(key=>judge.order[key]===name)
    const sheet=Math.floor(codes.indexOf(code)/6)+1
    return {
      link:<Link href={'/interlab/round'+round+'-'+sheet+'.png'} external>{round} · {code}</Link>,
      note:judge.reviews[code].note
    }
  }
  const search=report.results.search
  return <section className="trial">
    <Heading>How we selected Hippocratic Nova</Heading>
    <p>{report.candidates.length} variants · {rounds.length} rounds · {search.cases} search cases. Inter scored {search.inter} of {search.readings}. Each case carries equal weight in the reward. The selected variant was {report.winner}.</p>
    <div className="formula">Reward = case accuracy (%) − 0.5 × (10 − visual score) − 2 × new overflow flags</div>
    <p>Eligible variants must match or exceed Inter’s visual score in their round and add no overflow flags. A blinded GPT-6 review scored form (40%), spacing (30%) and recognition (30%). Small differences may reflect model variability. Human legibility remains untested.</p>
    <p>Open a round and letter to see the masked specimen. Inter appears at {rounds.map((_,i)=><span key={i}>{i>0?', ':''}{specimen(i+1,'Inter').link}</span>)}. <Link href="/interlab/search.csv.gz" download>Download search readings</Link></p>
    <Grid label="Nova design search" highlight={report.winner} columns={['Variant','Round · ID','Exact','Net vs Inter','Case avg','Visual / 10','Inter / 10','New flags','Reward','Eligible','Judge notes']}
      entries={report.candidates.map(c=>{
        const {link,note}=specimen(report.rounds.indexOf(c.phase)+1,c.name)
        return [c.name,link,c.exact,delta(c.wins-c.losses),c.caseAccuracy.toFixed(2)+'%',c.visual.toFixed(1),
          c.interVisual.toFixed(1),c.newClips,c.reward.toFixed(2),c.eligible?'Yes':'No',note]
      })}/>
  </section>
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
  const [reference,candidate]=fonts
  const held=rows.filter(r=>r.held)
  const nonArrow=rows.filter(r=>!/[↑↓]/.test(r.text))
  const rank=fonts.map(f=>({f,...measure(rows,f,reference)})).sort((a,b)=>b.rate-a.rate)
  const clinical=rank.find(r=>r.f===candidate)
  const bestHeld=fonts.map(f=>({f,...measure(held,f,reference)})).sort((a,b)=>b.rate-a.rate)[0]
  const columns=['Placements',names[reference],names[candidate],'Wins','Losses','Both wrong','Alternate','Net']
  return <>
    <p>{fonts.length} fonts · {new Set(rows.map(r=>r.id)).size} source-linked cases · {rows.length} scored placements · 18 simulated settings · 2 model sizes. Synthetic identifier tests are excluded. {cropped&&'One additional placement truncated both drug names in all fonts and is unscored.'}</p>
    <div className="findings">
      <div>Highest exact rate<b>{names[rank[0].f]}</b>{percent(rank[0].rate)} · {rank[0].hit} of {rank[0].total}</div>
      <div>Highest held-out rate<b>{names[bestHeld.f]}</b>{percent(bestHeld.rate)} · {bestHeld.hit} of {bestHeld.total}</div>
      <div>{candidate} vs {names[reference]}<b>{delta(clinical.win-clinical.loss)} exact readings</b>{clinical.win} wins · {clinical.loss} losses</div>
    </div>
    <p>{cropped&&<><Link href="/?review=character">Inspect one-character splits</Link> · </>}<Link href={"/?review=alternate"+mode}>See exact mix-ups</Link> · {!cropped&&<><Link href="/?review=held-wins">See the three held-out fixes vs Clinical</Link> · </>}<Link href={"/?review=loss"+mode}>Inspect every regression vs {names[reference]}</Link></p>
    {candidate==='Nova'&&<NovaResults held={held} rows={rows}/>}
    <Heading>All clinical readings</Heading>
    <p>Wins and losses compare each font with {names[reference]} on the same placement and model. Case average weights every case equally. Held out refers to the design split. Alternate counts exact substitutions of the listed confusion on single-target tasks.</p>
    <Grid label="All fonts" highlight={names[candidate]} columns={['Font','Exact','Rate','0.8B','2B','Case average','Held out','No arrows','Wins','Losses','Both wrong','Alternate']}
      entries={rank.map(r=>[names[r.f],r.hit+' / '+r.total,percent(r.rate),...r.models.map((n,i)=>n+' / '+r.counts[i]),
        percent(r.macro),percent(measure(held,r.f,reference).rate),percent(measure(nonArrow,r.f,reference).rate),
        r.win,r.loss,r.miss,r.other])}/>
    {cropped&&<InputComparison rows={rows}/>}
    <Heading>Reading errors and formatting</Heading>
    {cropped?<><p>Each box was transcribed independently. Separators between boxes were added after inference. A dropped decimal means the only edit was removing a period.</p>
    <Grid label="Error types" highlight={names[candidate]} columns={['Font','Strict misses','Dropped decimal','Other misses']}
      entries={rank.map(r=>[names[r.f],r.total-r.hit,r.lostPoint,r.total-r.hit-r.lostPoint])}/></>:<><p>Separator only means both label strings are correct, in order, with different whitespace or a vertical bar between them. The strict score counts these as errors. A dropped decimal means the only edit was removing a period.</p>
    <Grid label="Error types" highlight={names[candidate]} columns={['Font','Strict misses','Separator only','Dropped decimal','Other misses','Accepting separators']}
      entries={[...rank].sort((a,b)=>(b.hit+b.format)-(a.hit+a.format)).map(r=>[names[r.f],r.total-r.hit,r.format,r.lostPoint,r.total-r.hit-r.format-r.lostPoint,percent((r.hit+r.format)/r.total)])}/></>}
    <p>The reference set covers local desktop, print and mobile typefaces. Arial and Verdana appear in <Link external href="https://www.afb.org/blindness-and-low-vision/your-rights/rx-label-enable-campaign/guidelines-prescription-labeling">AFB prescription label guidance</Link>. No single Epic configuration is assumed. Capture sheets can differ slightly in rasterization. Some fonts use Liberation Sans for unsupported symbols.</p>
    <Heading>{names[candidate]} by setting</Heading>
    <Grid label="By setting" columns={['Setting',...columns]} entries={breakdown(rows,'place',reference,candidate)}/>
    <Heading>{names[candidate]} by writing category</Heading>
    <Grid label="By writing" columns={['Writing',...columns]} entries={breakdown(rows,'kind',reference,candidate)}/>
    {candidate==='Nova'&&<><AuditResults/><NewStrings/><NovaTrials/></>}
    {!cropped&&<Trials/>}
    {cropped&&<p>Hippocratic Refined was optimized using whole scenes. <Link href="/?view=stats&input=scene">Original design search and aesthetic review</Link></p>}
  </>
}
