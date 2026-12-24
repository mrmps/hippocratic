import {readFile} from 'node:fs/promises'
import {Heading} from '../../generated/base/heading'
import {Link} from '../../generated/base/link'
import Choices from './choices'
import './choices.css'

export const dynamic='force-dynamic'
export const metadata={title:'Two possible readings · Hippocratic'}

export default async function Page(){
  const data=JSON.parse(await readFile('public/decisions/decisions.json','utf8'))
  return <main className="decisions">
    <nav><strong>Hippocratic</strong>
      <Link href="/decisions" aria-current="page">Two possible readings</Link>
      <Link variant="muted" href="/g03.html">Clinical transfer</Link>
      <Link variant="muted" href="/g04.html">Meter readings</Link>
      <Link variant="muted" href="/confusions.html">Exact misreadings</Link>
      <Link variant="muted" href="/g02.html">Digit trial G02</Link>
      <Link variant="muted" href="/g01.html">G01</Link>
      <Link variant="muted" href="/misreads">Reported misreadings</Link>
      <Link variant="muted" href="/">Clinical cases</Link>
      <Link variant="muted" href="/decisions/decisions.csv" download>All scores ↓</Link>
      <Link variant="muted" href="/decisions/D01.zip" download>Trial D01 ↓</Link>
    </nav>
    <Heading level={1} size="xl3">Which value did the model see?</Heading>
    <p>Each reader chooses between two strings. The first three pairs reconstruct reported incidents. The remaining pairs are synthetic. A 50% score means the two choices have equal support. These scores cannot predict a physician’s chance of error.</p>
    <Choices {...data}/>
  </main>
}
