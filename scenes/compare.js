const $=id=>document.getElementById(id)
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const fonts={Auto:'Hippocratic + ID',Base:'Liberation Sans',Hippocratic:'Hippocratic',Inter:'Inter',Atkinson:'Atkinson Hyperlegible Next'}
const labels={incident:'Incident',report:'Confusion report',policy:'Hospital policy'}
const frames=[...document.querySelectorAll('thead select')]
function addComparators(){
  for(const font of ['Inter','Atkinson']){
    const th=document.createElement('th')
    th.scope='col'
    const select=document.createElement('select')
    select.setAttribute('aria-label','Font '+(frames.length+1))
    for(const [value,label] of Object.entries(fonts))select.add(new Option(label,value))
    select.value=font
    th.append(select)
    $('left').closest('tr').append(th)
    frames.push(select)
  }
}
function distinctFonts(changed){
  const used=new Set([changed.value])
  for(const el of frames){
    if(el===changed)continue
    if(used.has(el.value))el.value=[changed.previous,'Base','Auto','Inter','Atkinson'].find(f=>
      f&&(f!=='Clinical'||$('scope').value==='source')&&!used.has(f)&&!frames.some(other=>other.value===f))
    used.add(el.value)
  }
  for(const el of frames)el.previous=el.value
}
for(const el of frames){
  for(const [value,label] of Object.entries(fonts))el.add(new Option(label,value))
}
$('left').value='Base'
$('right').value='Auto'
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
  frames.forEach((el,i)=>{
    document.body.style.setProperty('--font'+i,el.value==='Auto'?'Hippocratic':el.value)
    document.body.style.setProperty('--idfont'+i,el.value==='Auto'?'Candidate':el.value)
  })
  if(tested){
    const clinical=frames.some(el=>el.value==='Clinical')
    $('splitPanel').hidden=!clinical
    if(!clinical)$('split').value=''
    $('intro').textContent='Boxes mark the ground truth in each image. Both Qwen3.5 models saw the image without boxes. '+(clinical?
      'Clinical changes the lowercase l, dots on i, letter spacing and arrows. Bold and numbers stay unchanged.':
      'Hippocratic + ID uses Hippocratic ID for identifiers and Hippocratic elsewhere.')
  }
  const limited=frames.some(el=>el.value==='Atkinson')
  $('fallback').hidden=!limited
}
function showIDs(){
  const specimen=all.find(({p})=>p==='film').c
  const variants=[['Current I · Tight spacing','Hippocratic','-1.6px'],['Current I · Normal spacing','Hippocratic','normal'],['First ID trial · Normal spacing','IDTrial','normal']]
  for(const [title,face,spacing] of variants){
    const panel=document.createElement('div')
    panel.innerHTML=`<h3>${title}</h3><div class="film"></div><div class="codes" style="font-family:${face};letter-spacing:${spacing}">O1I8   0118   01I8</div>`
    const root=panel.querySelector('.film').attachShadow({mode:'open'})
    root.innerHTML=`<style>*{box-sizing:border-box}.crop{position:absolute;left:min(0px,50% - 190px);top:calc(50% - 90px);width:1000px;height:660px;--film-spacing:${spacing}}
      .crop [data-focus]{font-family:${face},Hippocratic!important}</style>
      <div class="crop">${records({a:specimen.text,b:specimen.mistakenFor},specimen.illustration,'film')}</div>`
    $('variants').append(panel)
  }
}
function inScope({c,p}){
  switch($('scope').value){
    case 'source':return !c.synthetic
    case 'model':return c.evidence==='Model error'
    case 'control':return c.evidence==='Controlled pair'
    case 'focus':return c.focus?.where.includes(p)
    default:return true
  }
}
const models={small:'0.8B',large:'2B'}
const outcomes={win:'Wins',loss:'Regressions',error:'Both wrong',correct:'Both correct'}
let tested=false,filter=''
const idCase=c=>c.synthetic||c.id==='maude-559503'
const result=({c,p},font,side)=>Bench.get(c.id,p,font==='Auto'?(idCase(c)?'Candidate':'Hippocratic'):font,side)
function classify(reading,base,model){
  if(typeof reading?.[model]!=='string')return 'missing'
  const ok=reading[model]===reading.expected
  if(typeof base?.[model]==='string'&&base.expected===reading.expected&&ok!==(base[model]===base.expected))return ok?'win':'loss'
  return ok?'correct':'error'
}
function baseline(){
  return $('left').value
}
function summarize(records){
  const totals={win:0,loss:0,error:0,correct:0}
  const reference=baseline()
  const font=$('right').value
  const selected=records.filter(r=>{
    let match=!filter
    r.changes=0
    for(const side of r.sides){
      const reading=result(r,font,side),base=result(r,reference,side)
      for(const model of Object.keys(models)){
        if($('model').value&&$('model').value!==model)continue
        if(typeof base?.[model]!=='string'||reading?.expected!==base.expected)continue
        const state=classify(reading,base,model)
        if(state==='missing')continue
        totals[state]++
        if(state==='win'||state==='loss')r.changes++
        if(state===filter)match=true
      }
    }
    return match
  })
  $('against').textContent=fonts[font]+' vs '+fonts[reference]
  $('reference').textContent=fonts[reference]
  $('total').textContent=Bench.summary(totals)
  for(const button of $('outcomes').children){
    const key=button.dataset.result
    button.setAttribute('aria-pressed',key===filter)
    if(key)button.textContent=outcomes[key]+' '+totals[key].toLocaleString('en-US')
  }
  return selected
}
function readingHTML(record,font,side){
  const reading=result(record,font,side),base=result(record,baseline(),side)
  if(!reading)return '<div>Reading unavailable</div>'
  const labels={win:'Win',loss:'Loss',error:'Wrong',correct:'Exact',missing:'Missing'}
  const predictions=Object.entries(models).map(([model,name])=>{
    const state=classify(reading,base,model)
    return `<div class="readout" data-result="${state}"><small>${name}</small><code></code><strong>${labels[state]}</strong></div>`
  }).join('')
  const specimen=`<div class="sample">${reading.expected.split(' | ').map(t=>'<span>'+esc(t)+'</span>').join('')}</div>`
  return `<div class="test">${specimen}<div class="shot" data-side="${side}"></div>
    <div class="expected">Expected <code>${esc(reading.expected)}</code></div>${predictions}</div>`
}
function paint(tr){
  for(const host of tr.querySelectorAll('.shot')){
    const canvas=document.createElement('canvas')
    canvas.width=320
    canvas.height=160
    const reading=host.reading
    canvas.setAttribute('aria-label',settings[tr.record.p]+' · '+reading.expected)
    host.replaceChildren(canvas)
    Promise.resolve(Bench.paint(canvas,reading)).catch(()=>{
      if(canvas.isConnected)host.textContent='Image unavailable'
    })
  }
  mounted.add(tr)
}
function release(tr){
  if(!tested)return unmount(tr)
  for(const host of tr.querySelectorAll('.shot'))host.replaceChildren()
  mounted.delete(tr)
}
function compare(){
  observer?.disconnect()
  for(const tr of mounted)release(tr)
  const q=$('search').value.toLowerCase().trim()
  let data=all.filter(inScope).filter(({c,p})=>
    (!$('split').value||Bench.held.has(c.id)===($('split').value==='held'))&&
    (!$('kind').value||c.kind===$('kind').value)&&(!$('place').value||p===$('place').value)&&
    [c.id,c.text,c.mistakenFor,c.field,c.kind,c.summary,settings[p]].join(' ').toLowerCase().includes(q))
  if(tested)data=summarize(data)
  const rank=({c,p})=>c.id==='maude-559503'?0:c.focus?.where.includes(p)?1:c.evidence==='Model error'?2:c.synthetic?4:3
  if($('order').value==='tour')data.sort((a,b)=>rank(a)-rank(b))
  if($('order').value==='tour')data.sort((a,b)=>Number(b.primary)-Number(a.primary))
  if($('order').value==='changes')data.sort((a,b)=>b.changes-a.changes)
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
    const idFont=idCase(c)
    const origin=c.source?`<a href="${c.source}" target="_blank" rel="noopener" title="${esc(c.summary).replaceAll('"','&quot;')}">${c.synthetic?'Prior model error':labels[c.evidence]||c.evidence} ↗</a>`:'<small>Controlled pair</small>'
    const target=tested?result(record,'Base','a').expected:c.text
    const truth=c.synthetic?`<small>Ground truth A</small><b>${a}</b><small>Ground truth B</small><b>${b}</b>`:
      `<small>Ground truth</small><b>${esc(target)}</b>${target===c.text?`<small>Could be read as</small><b class="alternate">${b}</b>`:''}`
    tr.innerHTML=`<th scope="row"><div class="setting">${settings[p]}</div>
      ${truth}
      ${c.focus?.where.includes(p)?`<div class="reason">${esc(c.focus.reason)}</div>`:''}
      ${origin}
      <small>${c.synthetic?(c.model?c.model+' · '+c.font:'Synthetic')+' · '+c.mechanism:(c.reconstruction?'Reconstructed · ':'')+c.id}</small></th>`+
      frames.map(({value},n)=>{
        const sample=`<div class="sample" style="font-family:var(--face),Base"><span>${a}</span><span>${b}</span></div>`
        const content=tested?`<div class="tests"><div class="columnName">${fonts[value]}</div>${record.sides.map(side=>readingHTML(record,value,side)).join('')}</div>`:
          `<div class="frame" aria-hidden="true" data-place="${p}"></div>`+sample
        return `<td style="--face:var(--${idFont?'idfont':'font'}${n})">${content}</td>`
      }).join('')
    if(tested){
      for(const host of tr.querySelectorAll('.shot')){
        const value=frames[host.closest('td').cellIndex-1].value
        host.reading=result(record,value,host.dataset.side)
        host.parentElement.querySelectorAll('.readout code').forEach((code,i)=>{
          const text=host.reading[Object.keys(models)[i]]
          const expected=host.reading.expected
          code.innerHTML=Bench.transcription(text,expected)
          if(text&&text!==expected&&text.replace(/[\s|]/g,'')===expected.replace(/[\s|]/g,'')){
            const note=expected.includes('|')?'Spacing or separator only':'Spacing only'
            code.parentElement.insertAdjacentHTML('beforeend','<small class="format">'+note+'</small>')
          }
        })
      }
    }
    fragment.append(tr)
  }
  rows.replaceChildren(fragment)
  observer=new IntersectionObserver(entries=>{
    for(const entry of entries){
      const tr=entry.target
      if(!tr.isConnected)continue
      if(entry.isIntersecting&&!mounted.has(tr)){
        if(tested)paint(tr)
        else mount(tr)
      }
      if(!entry.isIntersecting&&mounted.has(tr))release(tr)
    }
  },{rootMargin:'1500px 0px'})
  for(const tr of rows.children)observer.observe(tr)
}
async function init(){
  const [data,css]=await Promise.all([fetch('writing.json').then(r=>r.json()),fetch('pack.css').then(r=>r.text())])
  settings=data.settings
  packCSS=css
  all=data.cases.flatMap(c=>c.appearsIn.map((p,i)=>({c,p,primary:i===0,sides:c.synthetic?['a','b']:['a']})))
  function options(){
    const included=all.filter(inScope)
    $('kind').length=$('place').length=1
    for(const kind of [...new Set(included.map(({c})=>c.kind))].sort())$('kind').add(new Option(kind,kind))
    for(const [key,value] of Object.entries(settings).filter(([key])=>included.some(r=>r.p===key)).sort((a,b)=>a[1].localeCompare(b[1])))$('place').add(new Option(value,key))
  }
  if(!capture){
    try{
      await Bench.ready
      filter=Bench.initialFilter()
      const params=new URLSearchParams(location.search)
      if(params.get('scope')==='source')$('scope').value='source'
      const hasClinical=all.every(r=>r.c.synthetic||result(r,'Clinical','a'))
      if(hasClinical&&await Promise.all([400,700].map(w=>document.fonts.load(w+' 20px Clinical'))).catch(()=>false)){
        fonts.Clinical='Hippocratic Clinical'
        $('clinical').hidden=false
        for(const el of frames){
          el.add(new Option(fonts.Clinical,'Clinical'))
          const requested=params.get(el.id)
          if(Object.hasOwn(fonts,requested))el.value=requested
        }
      }
      addComparators()
      distinctFonts($('right'))
      tested=true
      document.body.classList.add('tested')
      $('score').hidden=false
    }catch(e){
      $('intro').textContent='Model results could not load. Showing live renderings only.'
      console.error(e)
    }
  }
  function syncScope(){
    if(frames.some(el=>el.value==='Clinical')&&$('scope').value!=='source'){
      $('scope').value='source'
      options()
    }
  }
  syncScope()
  if(frames.some(el=>el.value==='Clinical'))$('order').value='changes'
  for(const el of frames)el.onchange=()=>{if(tested)distinctFonts(el);syncScope();updateFonts();if(tested)compare()}
  for(const button of $('outcomes').children)button.onclick=()=>{filter=button.dataset.result;compare()}
  $('model').onchange=compare
  const [id]=location.hash.slice(1).split('~')
  options()
  $('scope').onchange=()=>{
    if($('scope').value!=='source'){
      for(const el of frames)if(el.value==='Clinical')el.value=el.id==='right'?'Auto':'Base'
      if(tested)distinctFonts($('right'))
      updateFonts()
    }
    options()
    compare()
  }
  $('split').onchange=$('kind').onchange=$('place').onchange=$('order').onchange=compare
  $('search').oninput=compare
  $('reset').onclick=()=>{filter=$('split').value=$('model').value=$('search').value=$('kind').value=$('place').value='';$('scope').value='all';syncScope();options();compare()}
  await Promise.all([...Object.keys(fonts).slice(1),"Candidate"].flatMap(font=>[400,700].map(w=>document.fonts.load(w+' 20px '+font,'123I.μ'))))
  await document.fonts.load('24px IDTrial','I0')
  showIDs()
  updateFonts()
  if(!$('splitPanel').hidden&&new URLSearchParams(location.search).get('split')==='held')$('split').value='held'
  compare()
  if(id)($(location.hash.slice(1))||$(id))?.scrollIntoView()
}
init().catch(e=>{$('matches').textContent='The comparison could not load. Please reload.';console.error(e)})
