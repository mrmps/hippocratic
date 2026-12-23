const $=id=>document.getElementById(id)
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const fonts={Base:'Liberation Sans',Hippocratic:'Hippocratic',Inter:'Inter',Atkinson:'Atkinson Hyperlegible Next'}
const labels={incident:'Incident',report:'Confusion report',policy:'Hospital policy'}
const frames=[...document.querySelectorAll('thead select')]
for(const el of frames){
  for(const [value,label] of Object.entries(fonts))el.add(new Option(label,value))
}
$('right').value='Hippocratic'
let settings,all,packCSS,observer
const rows=$('rows')
const mounted=new Set()
const size=new ResizeObserver(entries=>{
  for(const {target} of entries)position(target)
})

// The lens is tied to the setting, never to the width of a font.
const lenses={
 pump:[510,203,680],meter:[492,290,620],pack:[472,318,790],
 scale:[433,356,740],syringe:[510,312,990],film:[230,129,500],
 ehr:[472,270,620],chart:[530,288,590],paper:[486,311,650],fax:[486,311,650],
 vial:[500,367,940],bottle:[500,333,940],drops:[500,354,920],flow:[506,351,560],
 pacs:[230,189,510],inventory:[552,360,640],results:[543,253,640],mar:[543,254,640]
}
function position(host){
  const stage=host.shadowRoot?.querySelector('.stage')
  if(!stage)return
  const [x,y,width]=lenses[host.dataset.place]
  const w=host.clientWidth,h=host.clientHeight
  const k=Math.max(w/width,h/660)
  const offset=(center,span,limit)=>Math.round(Math.min(0,Math.max(span-limit*k,span/2-center*k)))
  stage.style.transform='translate('+offset(x,w,1000)+'px,'+offset(y,h,660)+'px) scale('+k+')'
}
function mount(tr){
  const {c,p}=tr.record
  const render=['vial','bottle','drops'].includes(p)?products:['syringe','pack'].includes(p)?pack:
    ['pump','scale','flow','meter'].includes(p)?devices:['pacs','results','inventory','mar'].includes(p)?workstation:records
  const html=render({...c,a:c.text,b:c.mistakenFor,typeset:true},c.illustration,p)
  for(const host of tr.querySelectorAll('.frame')){
    const root=host.shadowRoot||host.attachShadow({mode:'open'})
    root.innerHTML=`<style>
      *{box-sizing:border-box}
      .stage{position:absolute;left:0;top:0;width:1000px;height:660px;transform-origin:0 0;overflow:hidden;font:16px/1.5 system-ui;color:#172b28}
      ${render===pack?packCSS:''}
      .stage [data-focus],.stage [data-option]{font-family:var(--face),Base!important}
    </style><div class="stage">${html}</div>`
    position(host)
    size.observe(host)
  }
  mounted.add(tr)
}
function unmount(tr){
  for(const host of tr.querySelectorAll('.frame')){
    size.unobserve(host)
    host.shadowRoot?.replaceChildren()
  }
  mounted.delete(tr)
}
function updateFonts(){
  frames.forEach((el,i)=>document.body.style.setProperty('--font'+i,el.value))
  const limited=frames.some(el=>el.value==='Atkinson')
  $('fallback').hidden=!limited
}
function compare(){
  observer?.disconnect()
  for(const tr of mounted)unmount(tr)
  const q=$('search').value.toLowerCase().trim()
  const data=all.filter(({c,p})=>
    (!$('kind').value||c.kind===$('kind').value)&&(!$('place').value||p===$('place').value)&&
    ($('changed').ariaPressed!=='true'||/[.I]/.test(c.text+c.mistakenFor))&&
    [c.id,c.text,c.mistakenFor,c.field,c.kind,c.summary,settings[p]].join(' ').toLowerCase().includes(q))
  if($('order').value==='tour')data.sort((a,b)=>Number(b.primary)-Number(a.primary))
  if($('order').value==='place')data.sort((a,b)=>settings[a.p].localeCompare(settings[b.p]))
  const count=(n,label)=>n+' '+label+(n===1?'':'s')
  $('matches').textContent=[count(new Set(data.map(r=>r.c.id)).size,'writing case'),
    count(data.length,'row'),count(new Set(data.map(r=>r.p)).size,'setting')].join('  ·  ')
  $('empty').hidden=!!data.length
  const fragment=document.createDocumentFragment()
  for(const record of data){
    const {c,p,primary}=record
    const tr=document.createElement('tr')
    tr.id=c.id+(primary?'':'~'+p)
    tr.record=record
    const a=esc(c.text),b=esc(c.mistakenFor)
    tr.innerHTML=`<th scope="row"><div class="setting">${settings[p]}</div>
      <small>Text</small><b>${a}</b><small>Could be read as</small><b>${b}</b>
      <a href="${c.source}" target="_blank" rel="noopener" title="${esc(c.summary).replaceAll('"','&quot;')}">${labels[c.evidence]||c.evidence} ↗</a>
      <small>${c.reconstruction?'Reconstructed · ':''}${c.id}</small></th>`+
      [0,1].map(n=>`<td style="--face:var(--font${n})">
      <div class="frame" aria-hidden="true" data-place="${p}"></div>
      <div class="sample" style="font-family:var(--face),Base"><span>${a}</span><span>${b}</span></div></td>`).join('')
    fragment.append(tr)
  }
  rows.replaceChildren(fragment)
  observer=new IntersectionObserver(entries=>{
    for(const entry of entries){
      const tr=entry.target
      if(!tr.isConnected)continue
      if(entry.isIntersecting&&!mounted.has(tr))mount(tr)
      if(!entry.isIntersecting&&mounted.has(tr))unmount(tr)
    }
  },{rootMargin:'1500px 0px'})
  for(const tr of rows.children)observer.observe(tr)
}
async function init(){
  const [data,css]=await Promise.all([fetch('writing.json').then(r=>r.json()),fetch('pack.css').then(r=>r.text())])
  settings=data.settings
  packCSS=css
  all=data.cases.flatMap(c=>c.appearsIn.map((p,i)=>({c,p,primary:i===0})))
  for(const kind of [...new Set(data.cases.map(c=>c.kind))].sort())$('kind').add(new Option(kind,kind))
  for(const [key,value] of Object.entries(settings).sort((a,b)=>a[1].localeCompare(b[1])))$('place').add(new Option(value,key))
  for(const el of frames)el.onchange=updateFonts
  $('kind').onchange=$('place').onchange=$('order').onchange=compare
  $('search').oninput=compare
  $('changed').onclick=()=>{$('changed').ariaPressed=String($('changed').ariaPressed!=='true');compare()}
  $('reset').onclick=()=>{$('search').value=$('kind').value=$('place').value='';$('changed').ariaPressed='false';compare()}
  await Promise.all(Object.keys(fonts).flatMap(font=>[400,700].map(w=>document.fonts.load(w+' 20px '+font,'123I.μ'))))
  updateFonts()
  compare()
  const [id]=location.hash.slice(1).split('~')
  if(id)($(location.hash.slice(1))||$(id))?.scrollIntoView()
}
init().catch(e=>{$('matches').textContent='The comparison could not load. Please reload.';console.error(e)})
