export function correct(answer) {
  return answer.typed.trim() === answer.text
}

function shuffle(items) {
  const result = [...items]
  const numbers = crypto.getRandomValues(new Uint32Array(items.length))
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor((i + 1) * numbers[i] / 4294967296)
    ;[result[i], result[j]] = [result[j], result[i]]
  }
  return result
}

// Keep the visual cue identical in both presentations, even for different text widths.
export function cue({Inter, Nova}) {
  const a = Inter.box, b = Nova.box
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1])
  return [x, y, Math.max(a[0]+a[2], b[0]+b[2])-x, Math.max(a[1]+a[3], b[1]+b[3])-y]
}

export function makeDeck(pool, count, history) {
  const previous = new Set(history.flatMap(run => run.answers.map(a => a.text.toLowerCase())))
  const previousCases = new Set(history.flatMap(run => run.answers.map(a => a.id)))
  const seen = new Set()
  const selected = []
  // Randomize cases before placements so cases with many scenes don't dominate.
  const cases = new Map()
  for (const pair of shuffle(pool)) {
    if (!cases.has(pair.id)) cases.set(pair.id, [])
    cases.get(pair.id).push(pair)
  }
  const groups = shuffle([...cases.values()]).sort((a,b) =>
    Number(previousCases.has(a[0].id)) - Number(previousCases.has(b[0].id)))
  for (const freshOnly of [true, false]) {
    for (const group of groups) {
      if (selected.length === count) break
      if (selected.some(pair => pair.id === group[0].id)) continue
      const pair = group.find(p => !seen.has(p.text.toLowerCase()) && (!freshOnly || !previous.has(p.text.toLowerCase())))
      if (!pair) continue
      seen.add(pair.text.toLowerCase())
      selected.push(pair)
    }
  }
  if (selected.length !== count) throw Error('Too few distinct cases. Choose a shorter test.')
  const order = shuffle(selected)
  const first = shuffle(order.map((_, i) => i < count/2 ? 'Nova' : 'Inter'))
  function trial(i, font) {
    const pair = order[i]
    const {key,id,place,kind,text,alternate,held} = pair
    return {key,id,place,kind,text,alternate,held,font,seenBefore:previous.has(text.toLowerCase())||previousCases.has(id),...pair[font],cue:cue(pair)}
  }
  const indexes = order.map((_, i) => i)
  // A constrained permutation separates repeats by at least half a block.
  const remaining = new Set(indexes)
  const second = indexes.map(j => {
    const eligible = [...remaining].filter(i => i <= j + count/2)
    const next = shuffle(eligible)[0]
    remaining.delete(next)
    return next
  })
  return [...indexes.map(i => trial(i, first[i])),
    ...second.map(i => trial(i, first[i] === 'Nova' ? 'Inter' : 'Nova'))]
}
