const $=id=>document.getElementById(id)
const conditions=[
  ['Liberation Sans','Base','normal'],
  ['Hippocratic ID','Candidate','normal'],
  ['Hippocratic','Hippocratic','normal'],
  ['First ID trial','IDTrial','normal']
]
function shuffle(items){
  for(let i=items.length-1;i>0;i--){
    const j=Math.floor(Math.random()*(i+1))
    ;[items[i],items[j]]=[items[j],items[i]]
  }
  return items
}
// Each style sees every O/0 and I/1 combination twice. The flanking characters
// rotate across styles to prevent an exact repeat within one session.
const trials=[]
for(const pair of ['OI','O1','0I','01']){
  for(const fillers of [['18','13','14','15'],['86','87','89','82']]){
    const variants=shuffle([0,1,2,3])
    fillers.forEach(([x,y],i)=>trials.push({style:variants[i],text:pair[0]+x+pair[1]+y}))
  }
}
shuffle(trials)
const responses=[]
let showing=false,startTime
const form=document.querySelector('form')
function present(){
  const trial=trials[responses.length]
  const [,family,spacing]=conditions[trial.style]
  $('count').textContent='Attempt '+(responses.length+1)+' of '+trials.length
  $('label').style.visibility='hidden'
  $('answer').value=''
  $('answer').readOnly=true
  $('answer').focus({preventScroll:true})
  $('code').textContent='ID '+trial.text
  $('code').style.fontFamily=family
  $('code').style.letterSpacing=spacing
  setTimeout(()=>{
    $('label').style.visibility='visible'
    startTime=performance.now()
    setTimeout(()=>{
      $('label').style.visibility='hidden'
      $('answer').readOnly=false
      $('answer').focus({preventScroll:true})
      showing=true
    },1000)
  },400)
}
function finish(){
  $('run').hidden=true
  $('done').hidden=false
  $('count').textContent='Your results'
  for(const [style] of conditions){
    const group=responses.filter(r=>r.style===style)
    const times=group.map(r=>r.elapsedMs).sort((a,b)=>a-b)
    const swaps=pair=>group.reduce((n,r)=>n+[...r.text].filter((x,i)=>
      x!==r.answer[i]&&pair.includes(x)&&pair.includes(r.answer[i])).length,0)
    document.querySelector('tbody').insertAdjacentHTML('beforeend',
      `<tr><th>${style}</th><td>${group.filter(r=>r.answer===r.text).length}/8</td><td>${swaps('I1')}</td><td>${swaps('O0')}</td><td>${swaps('08')}</td><td>${((times[3]+times[4])/2000).toFixed(2)}s</td></tr>`)
  }
}
form.onsubmit=e=>{
  e.preventDefault()
  if(!showing)return
  showing=false
  const {text,style}=trials[responses.length]
  responses.push({text,answer:$('answer').value.toUpperCase(),style:conditions[style][0],
    elapsedMs:Math.round(performance.now()-startTime),devicePixelRatio})
  if(responses.length===trials.length)finish()
  else present()
}
$('start').onclick=()=>{
  $('start').hidden=true
  $('run').hidden=false
  present()
}
$('download').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(responses,null,2)],{type:'application/json'}))
  a.download='id-transcriptions.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
Promise.all(conditions.map(([,face])=>document.fonts.load('24px '+face,'ID 01I8')))
  .then(()=>$('start').disabled=false)
  .catch(()=>$('count').textContent='Font load failed. Reload to try again.')
