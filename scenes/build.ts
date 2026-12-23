import {identifiers} from './id-pairs'
import {cases, focus, settings, type Setting} from './cases'
import {readFileSync, writeFileSync} from 'node:fs'

const source = JSON.parse(readFileSync('maude/results.json','utf8')).cases
const illustrations = Object.keys(JSON.parse(readFileSync('scenes/settings.json','utf8')))
const ids = new Set<string>()
const records = cases.map(c => {
  const evidence = source.find((item: {id:string}) => item.id === c.id)
  const illustration = illustrations.indexOf(c.id)
  if (!evidence || illustration < 0 || ids.has(c.id) || !c.text || !c.mistakenFor ||
      c.text === c.mistakenFor || !c.appearsIn.length ||
      new Set(c.appearsIn).size !== c.appearsIn.length || c.appearsIn.some(p=>!settings[p])) {
    throw new Error('Invalid case '+c.id)
  }
  ids.add(c.id)
  const {source:url, summary, mechanism, reconstruction, evidence:kind} = evidence
  return {...c, focus:focus[c.id], illustration, source:url, summary, mechanism, reconstruction,
    evidence:kind ?? (c.id.startsWith('maude-')?'Device report':'Guidance')}
})
const quote = (text:string) => '"'+text.replaceAll('"','""')+'"'
const unique = new Set<string>()
for (const c of identifiers) {
  const key = [c.text,c.mistakenFor].sort().join('|')
  if (unique.has(key) || ids.has(c.id) || !c.mechanism || c.text.length!==c.mistakenFor.length)
    throw new Error('Invalid identifier pair '+key)
  unique.add(key)
  ids.add(c.id)
}
const combined = [...records,...identifiers]
const rows = combined.flatMap(c=>c.appearsIn.map((place:Setting)=>
  [c.id,c.text,c.mistakenFor,place,settings[place],c.kind,c.evidence,c.source??'',
    ('focus' in c && (c.focus?.where as readonly Setting[] | undefined)?.includes(place))?'yes':'no',
    '#'+c.id+'~'+place].map(quote).join(',')))
writeFileSync('dist/room/placements.csv','id,text,mistakenFor,setting,environment,kind,evidence,source,focus,anchor\r\n'+rows.join('\r\n'))
writeFileSync('dist/room/writing.json',JSON.stringify({settings,cases:combined},null,2))
console.log(combined.length,'writing cases,',rows.length,'placements')
