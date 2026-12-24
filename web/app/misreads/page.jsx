import {readFile} from 'node:fs/promises'
import {Link} from '../../generated/base/link'
import {Heading} from '../../generated/base/heading'
import Review from './review'
import './review.css'

export const dynamic='force-dynamic'
export const metadata={title:'Reported misreadings · Hippocratic'}

export default async function Misreads(){
  const report=JSON.parse(await readFile('public/misreads/report.json','utf8'))
  return <main className="misreads">
    <nav><strong>Hippocratic</strong>
      <Link variant="muted" href="/decisions">Two possible readings</Link>
      <Link href="/misreads" aria-current="page">Reported misreadings</Link>
      <Link variant="muted" href="/">Clinical cases</Link>
      <Link variant="muted" href="/?view=stats">Original results</Link>
      <Link variant="muted" href="/misreads/readings.csv" download>Readings CSV ↓</Link>
      <Link variant="muted" href="/misreads/proof.zip" download>Evidence &amp; trial fonts ↓</Link>
    </nav>
    <Heading level={1} size="xl3">Reported misreadings</Heading>
    <p>Compare Hippocratic against Inter and Arial on reported visual errors. All images are reconstructions. Two Qwen models read the boxed field alone, without answer choices. These results cannot establish physician error rates or clinical benefit.</p>
    <Review report={report}/>
  </main>
}
