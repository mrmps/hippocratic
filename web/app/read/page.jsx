import { stimuli } from './stimuli'
import ReadingTest from './test'

export const dynamic = 'force-dynamic'
export const metadata = { title: 'Reading test · Hippocratic' }

export default async function Read() {
  const pairs = await stimuli()
  const example = pairs.find(pair => pair.text === '31.4' && pair.place === 'Glucose meter') || pairs[0]
  return <ReadingTest example={example} pool={pairs.filter(p => p.id !== example.id && p.text !== example.text)} />
}
