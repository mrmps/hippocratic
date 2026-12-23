const $=id=>document.getElementById(id)
const fonts={Base:'Liberation Sans',Hippocratic:'Hippocratic',IDTrial:'First ID trial',Candidate:'Hippocratic ID',Inter:'Inter',Atkinson:'Atkinson Hyperlegible Next'}
const selectors=[...document.querySelectorAll('thead select')]
const body=document.querySelector('tbody')
const labels={pacs:'CT   /   STUDY ID',inventory:'LOT   /   REF',film:'RADIOLOGY   AP'}
let settings,entries
const clipped = new ResizeObserver(records=>{
  for(const {target} of records){
    target.classList.toggle('cut',target.scrollWidth>target.clientWidth)
  }
})
const visible=new Set()
function measure(){
  for(const row of visible){
    for(const label of row.querySelectorAll('.label')){
      label.classList.toggle('cut',label.scrollWidth>label.clientWidth)
    }
  }
}
const near=new IntersectionObserver(records=>{
  for(const {target,isIntersecting} of records){
    if(!target.isConnected)continue
    if(isIntersecting)visible.add(target)
    else visible.delete(target)
    for(const label of target.querySelectorAll('.label')){
      if(isIntersecting)clipped.observe(label)
      else clipped.unobserve(label)
    }
  }
},{rootMargin:'600px'})
function update(){
  document.documentElement.style.setProperty('--pt',$('pt').value+'px')
  document.documentElement.style.setProperty('--weight',$('bold').ariaPressed==='true'?700:400)
  $('size').value=$('pt').value+' px'
  selectors.forEach((el,n)=>document.body.style.setProperty('--font'+n,el.value))
  requestAnimationFrame(measure)
  document.fonts.ready.then(measure)
}
function render(){
  const q=$('search').value.trim().toUpperCase()
  const filtered=entries.filter(({c,p})=>
    (!$('origin').value||c.evidence===$('origin').value)&&
    (!$('place').value||p===$('place').value)&&
    (!$('diff').value||c.mechanism.split(' · ').includes($('diff').value))&&
    (c.text.includes(q)||c.mistakenFor.includes(q)))
  const distinct=new Set(filtered.map(({c})=>c))
  const observed=[...distinct].filter(c=>c.source).length
  $('count').textContent=distinct.size+' distinct pairs · '+filtered.length+' rows · '+observed+' observed model errors · '+(distinct.size-observed)+' controlled pairs'
  $('empty').hidden=!!filtered.length
  near.disconnect()
  clipped.disconnect()
  visible.clear()
  body.innerHTML=filtered.map(({c,p})=>{
    const a=c.text,b=c.mistakenFor
    const source=c.source?`<a href="${c.source}" download>${c.model} error · ${c.font} ↓</a>`:'<small>Controlled pair</small>'
    return `<tr id="${c.id}~${p}"><th scope="row"><div class="setting">${settings[p]}</div>
      <div class="pair">${a}<span>→</span>${b}</div><small>${c.mechanism}</small>${source}</th>`+
      selectors.map((s,i)=>`<td data-name="${fonts[s.value]}" style="--face:var(--font${i})"><div class="label ${p}">
        <small>${labels[p]}</small><div><i>A</i>${a}</div><div><i>B</i>${b}</div></div></td>`).join('')+'</tr>'
  }).join('')
  for(const tr of body.children)near.observe(tr)
}
async function init(){
  const data=await fetch('writing.json').then(r=>r.json())
  settings=data.settings
  const ids=data.cases.filter(c=>c.synthetic)
  entries=[0,1].flatMap(n=>ids.map(c=>({c,p:c.appearsIn[n]})))
  for(const key of Object.keys(labels))$('place').add(new Option(settings[key],key))
  for(const key of new Set(ids.flatMap(c=>c.mechanism.split(' · '))))$('diff').add(new Option(key,key))
  selectors.forEach((el,i)=>{
    for(const [key,name] of Object.entries(fonts))el.add(new Option(name,key))
    el.selectedIndex=i
    el.onchange=()=>{
      for(const cell of body.querySelectorAll('td:nth-child('+(i+2)+')'))cell.dataset.name=fonts[el.value]
      update()
    }
  })
  $('search').oninput=$('diff').onchange=$('place').onchange=$('origin').onchange=render
  $('clear').onclick=()=>{$('search').value=$('origin').value=$('diff').value=$('place').value='';render()}
  $('bold').onclick=()=>{$('bold').ariaPressed=String($('bold').ariaPressed!=='true');update()}
  if(innerWidth<520)$('pt').value='20'
  $('pt').oninput=update
  await Promise.all(Object.keys(fonts).flatMap(f=>[400,700].map(w=>document.fonts.load(w+' 20px '+f,'O1I8'))))
  update()
  render()
  if(location.hash)$(location.hash.slice(1))?.scrollIntoView()
}
init().catch(e=>{$('count').textContent='Unable to load the comparisons. Reload to retry.';console.error(e)})
