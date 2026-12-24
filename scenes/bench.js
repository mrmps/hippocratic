const Bench = (() => {
  const readings=new Map(), assets=new Map(), held=new Set()
  const address=(...parts)=>parts.join('~')
  async function fetchAsset(path){
    const response=await fetch(path)
    if(!response.ok)throw Error('Could not load '+path)
    return response
  }
  const manifest=document.currentScript.dataset.manifest||'bench.json'
  const ready=(async()=>{
    const {rows,images,held:ids=[]}=await (await fetchAsset(manifest)).json()
    for(const id of ids)held.add(id)
    for(const [id,p,font,side,index,expected,small,large] of rows){
      const [key,file,start,length,patch,boxes]=images[index]
      readings.set(address(id,p,font,side),{key,file,start,length,patch,boxes,p,expected,small,large})
    }
    return rows
  })()
  function asset(path){
    if(!assets.has(path))assets.set(path,fetchAsset(path).then(async r=>
      path.endsWith('.png')?createImageBitmap(await r.blob()):r.arrayBuffer()
    ).catch(e=>{assets.delete(path);throw e}))
    return assets.get(path)
  }
  async function paint(canvas,{file,start,length,patch,p,key,boxes}){
    const [bytes,bg]=await Promise.all([asset(file),patch&&asset('bench-'+p+'.png')])
    const image=await createImageBitmap(new Blob([new Uint8Array(bytes,start,length)],{type:patch?'image/png':'image/webp'}))
    const ctx=canvas.getContext('2d')
    if(bg)ctx.drawImage(bg,0,0)
    ctx.drawImage(image,...(patch||[0,0]))
    image.close()
    canvas.dataset.key=key
    const host=canvas.closest('.shot')
    if(!host)return
    for(const [x,y,w,h] of boxes){
      const box=document.createElement('span')
      box.className='target-box'
      box.setAttribute('aria-hidden','true')
      box.style.cssText=`left:${(x-4)/3.2}%;top:${(y-2)/1.6}%;width:${(w+8)/3.2}%;height:${(h+4)/1.6}%`
      host.append(box)
    }
  }
  function transcription(value,expected){
    if(value==null)return 'Pending'
    if(!value)return '(empty)'
    const escape=text=>text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
    if(value===expected)return escape(value)
    let i=0,end=value.length,j=expected.length
    while(value[i]===expected[i]&&i<end)i++
    while(end>i&&j>i&&value[end-1]===expected[j-1]){end--;j--}
    return escape(value.slice(0,i))+'<mark>'+escape(value.slice(i,end))+'</mark>'+escape(value.slice(end))
  }
  function initialFilter(){
    const params=new URLSearchParams(location.search)
    const model=params.get('model')
    if(['small','large'].includes(model))document.getElementById('model').value=model
    const outcome=params.get('result')
    return [...document.querySelectorAll('button[data-result]')].some(b=>b.dataset.result===outcome)?outcome:''
  }
  function summary({win,loss,correct,error}){
    const pairs=win+loss+correct+error
    const delta=win-loss
    if(!pairs)return 'No paired readings'
    const change=delta===0?'Tied':Math.abs(delta)+(delta>0?' more':' fewer')+' exact '+(Math.abs(delta)===1?'read':'reads')
    return pairs.toLocaleString('en-US')+' comparisons · '+change
  }
  return {ready,held,transcription,initialFilter,summary,get:(...parts)=>readings.get(address(...parts))??null,paint}
})()
