import {readFile} from 'node:fs/promises'
import Table from './table'

export const dynamic = 'force-dynamic'

export default async function Page() {
  const {rows, images} = JSON.parse(await readFile('public/indicators.json','utf8'))
  const groups = new Map()
  for (const [id,setting,font,,index,text,small,large] of rows) {
    const key = id+'~'+setting
    if (!groups.has(key)) groups.set(key,{id,setting,key,text,reads:{}})
    const row = groups.get(key)
    if (row.text !== text) throw Error('Ground truth mismatch for '+key)
    const [hash,,,,,boxes] = images[index]
    row.reads[font] = {hash,box:boxes?.[0],outputs:[small,large]}
  }
  return <main>
    <nav><strong>Hippocratic</strong><a aria-current="page" href="/">Trend arrows</a>
      <a href="/clinical.html">Clinical writing</a><a href="/id.html">Identifiers</a>
      <a href="/signals-results.csv" download>Readings ↓</a><a href="/Signals.zip" download>Font kit ↓</a>
    </nav>
    <h1>Trend arrows</h1>
    <p>Compare each arrow and value with the ground truth. The orange box marks the enlarged detail. Both models saw the original image.</p>
    <Table rows={[...groups.values()].sort((a,b)=>a.id.localeCompare(b.id,'en',{numeric:true}))}/>
    <footer>Simulated settings · Qwen3.5 0.8B and 2B · Exact transcription includes spacing, the arrow and the full number. These scores do not measure human legibility or clinical safety.</footer>
  </main>
}
