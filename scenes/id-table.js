const $=id=>document.getElementById(id)
const fonts={Base:'Liberation Sans',Candidate:'Hippocratic ID',Hippocratic:'Hippocratic',IDTrial:'First ID trial',Inter:'Inter',Atkinson:'Atkinson Hyperlegible Next'}
const selectors=[...document.querySelectorAll('thead select')]
const body=document.querySelector('tbody')
const models={small:'0.8B',large:'2B'}
const verdict={correct:'Exact',win:'Win',loss:'Loss',error:'Wrong',missing:'—'}
let settings,entries,filter=''
const visible=new Set()
function measure(){
  for(const row of visible){
    for(const label of row.querySelectorAll('.live span')){
      label.classList.toggle('cut',label.scrollWidth>label.clientWidth)
    }
  }
}
function mount(cell){
  for(const photo of cell.querySelectorAll('.shot')){
    if(photo.firstChild)continue
    const canvas=document.createElement('canvas')
    canvas.width=320
    canvas.height=160
    photo.append(canvas)
    Promise.resolve(Bench.paint(canvas,photo.result)).catch(()=>{
      if(canvas.isConnected)photo.textContent='Image unavailable'
    })
  }
}
const near=new IntersectionObserver(records=>{
  for(const {target,isIntersecting} of records){
    if(!target.isConnected)continue
    if(isIntersecting){
      visible.add(target)
      mount(target)
    }else if(visible.delete(target)){
      for(const photo of target.querySelectorAll('.shot'))photo.replaceChildren()
    }
  }
  measure()
},{rootMargin:'950px'})
function update(){
  document.documentElement.style.setProperty('--pt',$('pt').value+'px')
  document.documentElement.style.setProperty('--weight',$('bold').ariaPressed==='true'?700:400)
  $('size').value=$('pt').value+' px'
  requestAnimationFrame(measure)
}
function outcome(actual,expected,base){
  if(actual==null)return 'missing'
  if(actual===expected)return base==null||base===expected?'correct':'win'
  return base===expected?'loss':'error'
}
function scores(row,modelsToCount){
  const counts={win:0,loss:0,error:0,correct:0,missing:0}
  for(const {expected,base,candidate} of row.fields){
    for(const model of modelsToCount){
      const status=base?.[model]==null?'missing':outcome(candidate?.[model],expected,base[model])
      counts[status]++
    }
  }
  return counts
}
function sample(p,font,{side,expected,base},result){
  const predictions=Object.entries(models).map(([key,name])=>{
    const value=result?.[key]
    const status=outcome(value,expected,base?.[key])
    const displayed=Bench.transcription(value,expected)
    return `<div class="readout" data-result="${status}"><small>${name}</small><code>${displayed}</code><strong>${verdict[status]}</strong></div>`
  }).join('')
  return `<div class="entry test"><div class="live"><i>${side.toUpperCase()}</i><span>${expected}</span></div>
    <div class="shot" data-side="${side}" role="img" aria-label="${settings[p]} · ${fonts[font]} · ${expected}">${result?'':'Image unavailable'}</div><div class="expected">Expected <code>${expected}</code></div>${predictions}</div>`
}
function fill(cell,row,font){
  cell.dataset.name=fonts[font]
  cell.style.setProperty('--face',font)
  const results=row.fields.map(({side})=>Bench.get(row.c.id,row.p,font,side))
  cell.innerHTML=row.fields.map((field,n)=>sample(row.p,font,field,results[n])).join('')
  cell.querySelectorAll('.shot').forEach((photo,n)=>{
    photo.result=results[n]
  })
  if(visible.has(cell.parentNode))mount(cell)
}
function render(){
  const q=$('search').value.trim().toUpperCase()
  const matched=entries.filter(({c,p})=>
    (!$('origin').value||c.evidence===$('origin').value)&&
    (!$('place').value||p===$('place').value)&&
    (!$('diff').value||c.mechanism.split(' · ').includes($('diff').value))&&
    (c.text.includes(q)||c.mistakenFor.includes(q)))
  const selected=$('model').value?[$('model').value]:Object.keys(models)
  const totals={win:0,loss:0,error:0,correct:0,missing:0}
  for(const row of matched){
    row.counts=scores(row,selected)
    for(const key of Object.keys(totals))totals[key]+=row.counts[key]
  }
  $('denominator').textContent=Bench.summary(totals)+(totals.missing?' · '+totals.missing+' pending':'')
  const labels={win:'Wins',loss:'Regressions',error:'Both wrong',correct:'Both correct'}
  for(const button of document.querySelectorAll('button[data-result]')){
    const key=button.dataset.result
    button.ariaPressed=String(filter===key)
    button.textContent=key?labels[key]+' '+totals[key].toLocaleString():'All rows'
  }
  const filtered=matched.filter(row=>!filter||row.counts[filter])
  const distinct=new Set(filtered.map(({c})=>c))
  const observed=[...distinct].filter(c=>c.source).length
  $('count').textContent=filtered.length+' rows · '+distinct.size+' pairs · '+observed+' prior model errors · '+(distinct.size-observed)+' controlled pairs'
  $('empty').hidden=!!filtered.length
  near.disconnect()
  visible.clear()
  const fragment=document.createDocumentFragment()
  for(const row of filtered){
    const {c,p,counts}=row
    const tr=document.createElement('tr')
    tr.id=c.id+'~'+p
    tr.entry=row
    const source=c.source?`<a href="${c.source}" download>Prior error · ${c.model} · ${c.font} ↓</a>`:'<small>Controlled pair</small>'
    tr.innerHTML=`<th scope="row"><div class="setting">${settings[p]}</div>
      <div class="pair">${c.text}<span>↔</span>${c.mistakenFor}</div><small>${c.mechanism}</small>${source}
      <div class="counts">${counts.win?`<span class="win">${counts.win} win${counts.win===1?'':'s'}</span>`:''}
      ${counts.loss?`<span class="loss">${counts.loss} loss${counts.loss===1?'':'es'}</span>`:''}</div></th>`
    for(const select of selectors)fill(tr.insertCell(),row,select.value)
    fragment.append(tr)
  }
  body.replaceChildren(fragment)
  for(const tr of body.children)near.observe(tr)
}
async function init(){
  const [data]=await Promise.all([
    fetch('writing.json').then(r=>r.json()),Bench.ready,
    ...Object.keys(fonts).flatMap(f=>[400,700].map(w=>document.fonts.load(w+' 20px '+f,'O1I8')))
  ])
  filter=Bench.initialFilter()
  settings=data.settings
  const ids=data.cases.filter(c=>c.synthetic)
  entries=[0,1].flatMap(n=>ids.map(c=>{
    const p=c.appearsIn[n]
    const fields=['a','b'].map(side=>({
      side,expected:side==='a'?c.text:c.mistakenFor,
      base:Bench.get(c.id,p,'Base',side),candidate:Bench.get(c.id,p,'Candidate',side)
    }))
    return {c,p,fields}
  }))
  for(const key of new Set(entries.map(row=>row.p)))$('place').add(new Option(settings[key],key))
  for(const key of new Set(ids.flatMap(c=>c.mechanism.split(' · '))))$('diff').add(new Option(key,key))
  selectors.forEach((el,i)=>{
    for(const [key,name] of Object.entries(fonts))el.add(new Option(name,key))
    el.selectedIndex=i
    el.onchange=()=>{
      for(const tr of body.children)fill(tr.cells[i+1],tr.entry,el.value)
      requestAnimationFrame(measure)
    }
  })
  for(const button of document.querySelectorAll('button[data-result]'))button.onclick=()=>{filter=button.dataset.result;render()}
  $('search').oninput=$('diff').onchange=$('place').onchange=$('origin').onchange=$('model').onchange=render
  $('clear').onclick=()=>{filter=$('model').value=$('search').value=$('origin').value=$('diff').value=$('place').value='';render()}
  $('bold').onclick=()=>{$('bold').ariaPressed=String($('bold').ariaPressed!=='true');update()}
  if(innerWidth<520)$('pt').value='20'
  $('pt').oninput=update
  window.addEventListener('resize',measure)
  update()
  render()
  if(location.hash)$(location.hash.slice(1))?.scrollIntoView()
}
init().catch(e=>{$('count').textContent='Unable to load the comparisons. Reload to retry.';console.error(e)})
