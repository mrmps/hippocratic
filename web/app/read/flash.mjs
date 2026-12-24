export function flash(img, frame, ms, onDone) {
  const width=frame.getBoundingClientRect().width
  let id, cueTime, start, done=false
  function finish(end,reason) {
    if(done)return
    done=true
    img.style.visibility='hidden'
    cancelAnimationFrame(id)
    const exposureMs=start==null?0:Math.round((end-start)*10)/10
    if(!reason && Math.abs(exposureMs-ms)>40)reason='Timing drift'
    onDone({width,exposureMs,interrupted:Boolean(reason),reason,end:performance.now()})
  }
  function interrupt(){finish(performance.now(),'Window changed')}
  function tick(now) {
    if(document.hidden)return interrupt()
    if(cueTime==null)cueTime=now
    if(start==null && now-cueTime>=600){
      const r=frame.getBoundingClientRect()
      if(r.width!==width||r.top<0||r.bottom>window.innerHeight)return interrupt()
      img.style.visibility='visible'
      start=now
    } else if(start!=null && now-start>=ms-1){
      finish(now)
      return
    }
    id=requestAnimationFrame(tick)
  }
  document.addEventListener('visibilitychange',interrupt)
  window.addEventListener('blur',interrupt)
  window.addEventListener('resize',interrupt)
  window.addEventListener('scroll',interrupt)
  id=requestAnimationFrame(tick)
  return ()=>{
    cancelAnimationFrame(id)
    img.style.visibility='hidden'
    document.removeEventListener('visibilitychange',interrupt)
    window.removeEventListener('blur',interrupt)
    window.removeEventListener('resize',interrupt)
    window.removeEventListener('scroll',interrupt)
  }
}
