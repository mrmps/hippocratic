const $=id=>document.getElementById(id)
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const names={pump:'Infusion pump',meter:'Glucose meter',pack:'Device packaging',vial:'Injection vials',scale:'Syringe scale',syringe:'Syringe packaging',drops:'Dropper bottles',flow:'Flow meter',film:'Radiology film',ehr:'Order entry',chart:'Medication chart',paper:'Paper order',fax:'Faxed order',bottle:'Pharmacy bottles'}
const prompts={
 decimal:'Does the point survive at a glance? Try changing its weight while holding spacing fixed.',
 letters:'Which stroke distinguishes the two readings? Test changing that stroke alone.',
 digits:'Is the distinguishing stroke still visible when softened?',
 name:'Where do the names first diverge? Try emphasizing that part alone.',
 truncation:'How much column width would let the distinguishing suffix appear?',
 notation:'Would spelling out the abbreviation remove ambiguity that a font cannot resolve?',
 case:'Do the selected capitals draw your eye to the part that differs?',
 product:'Can you identify the formulation before the shared part of the name draws your eye?',
 boundary:'Try increasing only the gap between the number and its neighbor.',
 join:'Does the last letter look like part of the number? Try a wider word space.',
 sign:'Can you tell which way the mark points from a distance?'
}
const custom={
 1:'Inspect the gap after 2. The segmented display is illustrative. Its spacing must be changed in the display itself.',
 3:'Does the wrapper reflection hide the gap before 1? Check the printing and material separately.',
 4:'Look at the mirrored segments. Changing an installed font would leave these fixed shapes intact.',
 11:'The simulated white streak crosses the numbers. Would a printed duplicate survive a damaged line?',
 14:'Inspect the corner on each wrapper. Try moving just the volume beside the product description.',
 15:'Only the first unit is shown. Check whether the change across screens is visible enough.',
 20:'Cover the caps. Which part of the label tells you what the bottle contains?',
 26:'Compare the heights on either side of the point. Try equal-size digits.',
 35:'Look at the faint mark between 4 and 5. Test dot weight under the same print loss.',
 47:'Which time period does the suffix mean? Typography alone cannot supply the answer.'
}
let cases=[],index=0,zoomed=false,notes={},far=false,alternate=false,point=null
try{notes=JSON.parse(localStorage.getItem('room-v1')||'{}')}catch{}
function fit(){
 const frame=$('frame'), stage=$('stage'), focus=stage.querySelector('[data-focus]')
 if(!focus)return
 stage.style.transform='none'
 const r=focus.getBoundingClientRect(), origin=stage.getBoundingClientRect()
 const z=far?0.44:zoomed?Math.min(3,870/r.width):1
 const offset=(center,size)=>far?size*(1-z)/2:Math.min(0,Math.max(size*(1-z),size/2-center*z))
 stage.style.transform='scale('+frame.clientWidth/1000+') translate('+offset(point?.x??r.x+r.width/2-origin.x,1000)+'px,'+offset(point?.y??r.y+r.height/2-origin.y,660)+'px) scale('+z+')'
 frame.style.cursor=zoomed?'zoom-out':'zoom-in'
 $('far').setAttribute('aria-pressed',far)
 $('zoom').textContent=zoomed?'− Full view':'＋ Inspect'
}
function thumb(i,detail=false){
 const x=cases[i]
 return `<button class="thumb" data-index="${i}"><div style="background-position:${i%9*12.5}% ${Math.floor(i/9)*100/12}%"></div><span>${i+1}</span>${names[x.type]}${detail?`<small>${esc(x.title)}</small>`:''}</button>`
}
function draw(){
 const c=cases[index],type=c.type
 const render=['vial','bottle','drops'].includes(type)?products:['syringe','pack'].includes(type)?pack:['pump','scale','flow','meter'].includes(type)?devices:records
 $('stage').innerHTML=render(alternate?{...c,a:c.b,b:c.a}:c,index,type)
 $('flip').textContent=alternate?'Showing alternate · Restore original':'Show alternate in scene'
 $('flip').setAttribute('aria-pressed',alternate)
 fit()
}
function show(i){
 index=(i+cases.length)%cases.length
 const c=cases[index], type=c.type, isMeter=type==='meter'&&index!==28
 far=false
 point=null
 alternate=false
 $('flip').hidden=true
 draw()
 $('title').textContent=names[type]
 $('count').textContent=(index+1)+' / '+cases.length
 $('intro').hidden=false
 $('question').textContent=({ehr:'Read both entries as far as the column allows.',bottle:'Read the two labels from left to right.',drops:'Read the two labels from left to right.',vial:'Read the names or strengths on both vials.',pack:'Read the field above the barcode.',film:'Read the identifier in the corner.',syringe:'Read the small print on the wrapper.'})[type]||'Read the value or text once at this size, then inspect it up close.'
 $('reading').value=notes[c.id]?.reading||''
 $('note').value=notes[c.id]?.change||''
 $('status').textContent='Private to this browser'
 $('answer').hidden=true
 $('reveal').textContent='Reveal comparison'
 $('reveal').setAttribute('aria-expanded',false)
 const origin=index<31?'FDA MAUDE '+c.id.slice(6):index<35?'ISMP guidance':({policy:'Hospital policy',report:'Confusion report',incident:'Reported incident'})[c.evidence]
 $('answer').innerHTML=`<b>${esc(c.a)}</b><b>${esc(c.b)}</b><small>Comparison pair · Order does not indicate intent</small>
 <p>${esc(c.summary.replace("without simulating the print defect","with a simulated print defect"))}</p><a href="${c.source}" target="_blank" rel="noopener">${origin} ↗</a>
 ${c.reconstruction?'<small>Reconstructed text or scenario</small>':''}
 <p>${custom[index]||prompts[c.mechanism]}</p>${isMeter?'<small>Fixed LCD segments · No font outlines</small>':''}`
 zoomed=false
 $('stage').style.filter=''
 $('soft').setAttribute('aria-pressed',false)
 $('strip').innerHTML=[0,1,20,35,29,14,22,9,113,83,21,11].filter(n=>n!==index).slice(0,6).map(n=>thumb(n)).join('')
 fit()
 document.fonts.ready.then(fit)
}
function go(i){
 const id=cases[(i+cases.length)%cases.length].id
 if(location.hash!=='#'+id)location.hash=id
 window.scrollTo(0,0)
}
function route(){show(Math.max(0,cases.findIndex(c=>c.id===location.hash.slice(1))))}
function filter(){
 const q=$('find').value.toLowerCase()
 $('grid').innerHTML=cases.map((c,i)=>
  (!$('setting').value||c.type===$('setting').value)&&(!$('issue').value||c.mechanism===$('issue').value)&&
  [i+1,c.a,c.b,c.id,c.title,c.summary,c.evidence,names[c.type]].join(' ').toLowerCase().includes(q)?thumb(i,true):'').join('')||'No matches'
}
function browse(){filter();$('library').showModal()}
$('browse').onclick=$('all').onclick=browse
$('find').oninput=$('setting').onchange=$('issue').onchange=filter
$('research').onclick=()=>$('studies').showModal()
$('policy').onclick=()=>{$('studies').close();go(113)}
$('grid').onclick=$('strip').onclick=e=>{
 const t=e.target.closest('.thumb')
 if(t){$('library').close();go(+t.dataset.index)}
}
$('next').onclick=()=>go(index+1)
$('prev').onclick=()=>go(index-1)
$('zoom').onclick=$('frame').onclick=e=>{
 const r=$('frame').getBoundingClientRect()
 point=!zoomed&&!far&&e.currentTarget===$('frame')?{x:1000*(e.clientX-r.x)/r.width,y:660*(e.clientY-r.y)/r.height}:null
 far=false
 zoomed=!zoomed
 fit()
}
$('far').onclick=()=>{zoomed=false;far=!far;fit()}
$('flip').onclick=()=>{alternate=!alternate;draw()}
$('soft').onclick=()=>{
 const on=!$('stage').style.filter
 $('stage').style.filter=on?'blur(1.65px)':''
 $('soft').setAttribute('aria-pressed',on)
}
$('reveal').onclick=()=>{
 const open=$('answer').hidden
 $('flip').hidden=!open||['bottle','vial','drops','ehr'].includes(cases[index].type)||[4,7,14,19].includes(index)
 if(!open&&alternate){alternate=false;draw()}
 $('answer').hidden=!open
 $('intro').hidden=open
 $('reveal').setAttribute('aria-expanded',open)
 $('reveal').textContent=open?'Hide comparison':'Reveal comparison'
}
$('reading').oninput=$('note').oninput=()=>{
 const c=cases[index]
 notes[c.id]={reading:$('reading').value,change:$('note').value,source:c.source,a:c.a,b:c.b}
 try{localStorage.setItem('room-v1',JSON.stringify(notes));$('status').textContent='Saved in this browser'}
 catch{$('status').textContent='Temporary only · Export before leaving'}
}
$('save').onclick=()=>{
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(notes,null,2)],{type:'application/json'}))
 a.download='hippocratic-notes.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
document.onkeydown=e=>{
 if(document.querySelector('dialog[open]')||e.target.matches('input,textarea,select'))return
 if(e.key==='ArrowRight')go(index+1)
 if(e.key==='ArrowLeft')go(index-1)
}
fetch('cases.json').then(r=>r.json()).then(data=>{
 cases=data
 $('setting').add(new Option('All settings',''))
 for(const [key,name] of Object.entries(names))$('setting').add(new Option(name,key))
 for(const key of Object.keys(prompts))$('issue').add(new Option(key,key))
 window.onhashchange=route
 new ResizeObserver(fit).observe($('frame'))
 route()
})
