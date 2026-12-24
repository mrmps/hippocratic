import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs'
import {stimuli} from './app/read/stimuli.js'
import {cue} from './app/read/protocol.js'
import {flash} from './app/read/flash.mjs'

const dir='../dist/panel'
const {pool}=await stimuli()
const pairs=new Map(pool.map(p=>[p.key,p]))
const order=JSON.parse(readFileSync('../vision/panel-order.json'))
const forms={}
const template=readFileSync('reader.html','utf8').replace('/* FLASH */',()=>flash.toString())
const render=trials=>template.replace('/* FORMS */',()=>JSON.stringify(trials).replaceAll('<','\\u003c'))
mkdirSync(dir,{recursive:true})
for(const [i,block] of order.entries()){
  for(const side of ['A','B']){
    const form=i+1+side
    forms[form]=block.map(([key,first])=>{
      const p=pairs.get(key)
      const font=side==='A'?first:first==='Inter'?'Nova':'Inter'
      const src=p[font].src.slice(1)
      return {key,font,src,box:cue(p),text:p.text,place:p.place,kind:p.kind}
    })
    const embedded=forms[form].map(({key,place,box,src})=>({
      key,place,box,src:'data:image/webp;base64,'+readFileSync('public/'+src).toString('base64')
    }))
    writeFileSync(dir+'/Reader-'+form+'.html',render({[form]:embedded}))
  }
}
writeFileSync(dir+'/manifest.json',JSON.stringify({version:'nova-panel-1',ms:350,forms},null,2)+'\n')
copyFileSync('../vision/panel_results.py',dir+'/panel_results.py')
copyFileSync('../vision/panel-guide.txt',dir+'/Start here.txt')
