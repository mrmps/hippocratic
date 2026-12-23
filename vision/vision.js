const el=id=>document.getElementById(id)
const faces=['Liberation Sans','Hippocratic','ID trial','Atkinson','Inter']
const categories=['ID','Control','Decimal','Integer']
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const pct=(a,b)=>Math.round(100*a/b)+'%'
const designs=Math.random()<.5?['Hippocratic','IDTrial']:['IDTrial','Hippocratic']
el('panel').innerHTML=designs.map((font,i)=>`<div style="font-family:${font}"><small>${i?'B':'A'}</small>O1I8 &nbsp; 0118 &nbsp; 08I2<br>X2K7 &nbsp; 1I80 &nbsp; B6K3</div>`).join('')
el('taste').onsubmit=e=>{
  e.preventDefault()
  const answers=Object.fromEntries(new FormData(e.target))
  let status='Saved locally'
  try{
    const votes=JSON.parse(localStorage.getItem('id-ratings')||'[]')
    votes.push({designs,answers})
    localStorage.setItem('id-ratings',JSON.stringify(votes))
  }catch{status='Storage unavailable'}
  el('reveal').textContent=status+' · A = '+designs[0]+' · B = '+designs[1]
  for(const input of e.target.elements)input.disabled=true
}
function draw(data){
  const read=Number(el('model').value)
  const norm=x=>el('mode').value==='upper'?x.toUpperCase():x
  const ok=r=>norm(r[read])===norm(r[1])
  const high=r=>r[read+1]>=.90
  const selected=data.filter(r=>(!el('size').value||+el('size').value===r[2])&&(!el('blur').value||+el('blur').value===r[3]))
  let html=['Typeface','Hard IDs','Control IDs','Decimals','Integers'].map(x=>'<b>'+x+'</b>').join('')
  for(const face of faces){
    html+='<strong>'+face+'</strong>'
    for(const kind of categories){
      const rows=selected.filter(r=>r[0]===kind&&r[4]===face)
      const n=rows.filter(ok).length
      const rate=pct(n,rows.length)
      html+=rows.length?`<div class="rate" style="--p:${rate}">${rate}<small>${n} / ${rows.length}</small></div>`:'<div>—</div>'
    }
  }
  el('grid').innerHTML=html
  const groups=new Map()
  for(const row of selected){
    const k=JSON.stringify(row.slice(0,4))
    if(!groups.has(k))groups.set(k,[])
    groups.get(k).push(row)
  }
  const items=[...groups.values()].map(group=>group.sort((a,b)=>faces.indexOf(a[4])-faces.indexOf(b[4])))
  const ids=items.filter(g=>g[0][0]==='ID')
  const confident=selected.filter(r=>r[0]==='ID'&&high(r))
  const wins=ids.filter(g=>!ok(g[1])&&ok(g[2])).length
  const losses=ids.filter(g=>ok(g[1])&&!ok(g[2])).length
  const extra=ids.reduce((sum,g)=>sum+g[2][5]-g[1][5],0)/ids.reduce((sum,g)=>sum+g[1][5],0)
  el('findings').textContent=`Across ${ids.length} matched IDs, the trial fixed ${wins} Hippocratic errors and introduced ${losses}. It used ${(100*extra).toFixed(1)}% more width overall. Across fonts, ${confident.filter(r=>!ok(r)).length} of ${confident.length} ID readings with every output token at or above 90% were wrong.`
  let pairTable=['Typeface','O / 0 collisions','I / 1 collisions','All collisions','Both correct'].map(x=>'<b>'+x+'</b>').join('')
  for(const face of faces){
    const examples=ids.map(g=>g.find(r=>r[4]===face))
    const byKey=new Map(examples.map(r=>[[r[1],r[2],r[3]].join('|'),r]))
    const counts=['O','I'].map((letter,i)=>{
      const pairs=examples.filter(r=>r[1].includes(letter)).map(r=>[r,byKey.get([r[1].replace(letter,String(i)),r[2],r[3]].join('|'))])
      return [pairs.filter(([a,b])=>norm(a[read])===norm(b[read])).length,pairs.filter(([a,b])=>ok(a)&&ok(b)).length,pairs.length]
    })
    const totals=counts[0].map((x,i)=>x+counts[1][i])
    pairTable+='<strong>'+face+'</strong>'+counts.map(([n,,total])=>'<div>'+n+' / '+total+'</div>').join('')+
      '<div>'+totals[0]+' / '+totals[2]+'</div><div>'+totals[1]+' / '+totals[2]+'</div>'
  }
  el('pairs').innerHTML=pairTable
  const filters={split:g=>g.some(ok)&&!g.every(ok),error:g=>!g.every(ok),high:g=>g.some(r=>high(r)&&!ok(r)),all:()=>true}
  const show=items.filter(g=>(!el('kind').value||g[0][0]===el('kind').value)&&filters[el('filter').value](g))
  el('total').textContent=show.length+' matching conditions. The number beside each reading is its lowest token probability.'
  el('examples').innerHTML=show.map(g=>{
    const [,text,size,blur]=g[0]
    return `<section class="example"><h3>Expected ${esc(text)} <small>${size}px · ${blur?'blurred':'clear'}</small></h3>`+g.map(r=>
      `<div class="read"><span>${r[4]}</span><div class="crop" style="background-position:-${r[6]%32*160}px -${Math.floor(r[6]/32)*64}px"></div>
       <span class="output ${ok(r)?'':'bad'}">${esc(r[read])||'∅'}<small>${ok(r)?'✓':'×'} ${(100*r[read+1]).toFixed(1)}%</small></span></div>`).join('')+'</section>'
  }).join('')
}
fetch('observations.json').then(r=>r.json()).then(data=>{
  document.querySelectorAll('select').forEach(s=>s.onchange=()=>draw(data))
  draw(data)
}).catch(()=>el('findings').textContent='Could not load the results. Reload to try again.')
