import { stimuli } from './stimuli'
import ReadingTest from './test'

export const dynamic = 'force-dynamic'
export const metadata = { title: 'Reading test · Hippocratic' }

export default async function Read() {
  const {pool,example}=await stimuli()
  return <ReadingTest example={example} pool={pool.filter(p=>p.Inter.src!==p.Nova.src)} />
}
