async ({fonts,sizes,phases,pairs}) => {
  const canvas=document.createElement("canvas"), W=48,H=30;
  canvas.width=10*W; canvas.height=10*H;
  const ctx=canvas.getContext("2d",{willReadFrequently:true});
  const data=[];
  for(const [name,src] of Object.entries(fonts)){
    if(src){
      const font=await new FontFace(name,'url(data:font/ttf;base64,'+src+')').load()
      document.fonts.add(font)
    }
    const family=src?name+', Arial':'Arial'
    for(const px of sizes){
      ctx.font=px+'px '+family;
      let n=0,changed=0,shift=0,touch=0,near=0,weak=0,erased=0,blurLoss=0,ink=0;
      for(const x of phases){
        function tile(dot){
          ctx.clearRect(0,0,canvas.width,canvas.height)
          pairs.forEach(i=>ctx.fillText(Math.floor(i/10)+dot+(i%10),i%10*W+3+x,Math.floor(i/10)*H+23))
          return ctx.getImageData(0,0,canvas.width,canvas.height).data
        }
        const a=tile('.'),z=tile(' '),stride=4*canvas.width;
        for(const i of pairs){
          let peak=0,soft=0,hit=false,close=false,moved=false,sum=0;
          const start=(Math.floor(i/10)*H+1)*stride+4*(i%10*W+1)+3
          for(let y=0;y<H-2;y++)for(let j=0;j<W-2;j++){
            const k=start+y*stride+j*4,v=a[k]-z[k]
            if(v<0)moved=true
            if(v<=0)continue
            sum+=v;peak=Math.max(peak,v)
            const neighbors=[k-4,k+4,k-stride,k+stride]
            let blurred=4*v
            for(const b of neighbors){
              blurred+=a[b]-z[b]
              if(v>=128&&z[b]>=128)hit=true
              if(v>=64&&z[b]>=64)close=true
            }
            soft=Math.max(soft,blurred/8)
          }
          n++;touch+=hit;near+=close;shift+=moved
          weak+=peak<192; erased+=peak<230; blurLoss+=soft<160;
          ink+=sum/255/(px*px)
        }
      }
      for(const i of pairs){
        const val=Math.floor(i/10)+'.'+i%10;
        ctx.font=px+'px Arial';const w=ctx.measureText(val).width
        ctx.font=px+'px '+family;changed+=Math.abs(ctx.measureText(val).width-w)>0.001
      }
      data.push({name,px,n,changed,shift,touch,near,weak,erased,blurLoss,ink})
    }
    if(src)document.fonts.forEach(f=>{if(f.family===name)document.fonts.delete(f)})
  }
  return data
}
