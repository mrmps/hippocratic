export const names = {
  Nova:'Hippocratic Nova', Base:'Liberation Sans', Hippocratic:'Hippocratic 0.102', Clinical:'Hippocratic Clinical',
  Inter:'Inter', Atkinson:'Atkinson Hyperlegible Next', Candidate:'Hippocratic ID', IDTrial:'First ID trial',
  Arial:'Arial', Tahoma:'Tahoma', Verdana:'Verdana', Times:'Times New Roman', Helvetica:'Helvetica',
  Courier:'Courier New', Narrow:'Arial Narrow', Roboto:'Roboto', Georgia:'Georgia', Refined:'Hippocratic Refined'
}
export function available(rows,ids) {
  const order=ids?['Base','Candidate','Hippocratic','Inter','Atkinson','IDTrial']:
    ['Arial','Refined','Clinical','Verdana','Hippocratic','Base','Tahoma','Helvetica','Inter','Times','Roboto','Atkinson','Courier','Narrow','Georgia']
  if(!ids&&rows[0]?.reads.Nova){
    order.splice(order.indexOf('Inter'),1)
    order.unshift('Inter','Nova')
  }
  return order.filter(f=>rows.some(r=>r.reads[f]))
}
export function outcome(row,reference,candidate,i) {
  if(row.excluded)return null
  const a=row.reads[reference]?.outputs[i], b=row.reads[candidate]?.outputs[i]
  if(a==null||b==null)return null
  return b===row.text?(a===row.text?'exact':'win'):(a===row.text?'loss':'miss')
}
export function separatorOnly(text,value) {
  const [a,b]=text.split(' | ')
  return Boolean(b && value && value!==text && value.startsWith(a) && value.endsWith(b)
    && /^[\s|]+$/.test(value.slice(a.length,-b.length)))
}
export function measure(rows,face,reference) {
  const stats={win:0,loss:0,exact:0,miss:0,other:0,format:0,lostPoint:0,paired:0,total:0,hit:0,models:[0,0],counts:[0,0]}
  const cases=new Map()
  for(const row of rows) {
    const read=row.reads[face]
    if(!read)continue
    for(const [i,value] of read.outputs.entries()){
      if(typeof value!=='string')continue
      const correct=Number(value===row.text)
      stats.hit+=correct
      stats.total++
      stats.models[i]+=correct
      stats.counts[i]++
      if(separatorOnly(row.text,value))stats.format++
      if(row.text.includes('.') && value===row.text.replace('.',''))stats.lostPoint++
      const state=outcome(row,reference,face,i)
      if(state){stats[state]++;stats.paired++}
      if(value===row.alternate&&row.text===row.intended)stats.other++
      const prior=cases.get(row.id)||[0,0]
      cases.set(row.id,[prior[0]+correct,prior[1]+1])
    }
  }
  stats.rate=stats.total?stats.hit/stats.total:0
  stats.macro=cases.size?[...cases.values()].reduce((sum,[hits,n])=>sum+hits/n,0)/cases.size:0
  return stats
}

// One non-space insertion, deletion or substitution. Keep case and punctuation.
function singleEdit(a,b) {
  if(a.length<b.length)return singleEdit(b,a)
  if(a===b||a.length-b.length>1)return false
  let i=0
  while(a[i]===b[i])i++
  const same=a.length===b.length
  return !/\s/.test(a[i])&&(!same||!/\s/.test(b[i]))&&a.slice(i+1)===b.slice(same?i+1:i)
}

export function oneCharacterSplit(row,reference,candidate,i) {
  const state=outcome(row,reference,candidate,i)
  if(state!=='win'&&state!=='loss')return false
  const miss=row.reads[state==='win'?reference:candidate].outputs[i]
  return singleEdit(row.text,miss)
}
