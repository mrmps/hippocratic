// The glare and print dropout are illustrative. The reports supply no pixel measurements.
function pack(c,i,type) {
  const syringe=type==='syringe', two=[14,19].includes(i)
  const field=({3:'Connector',5:'Size',6:'Use by',11:'Lot',24:'Size'})[i]
  const barcode='<div class="bars"></div>'
  const row=(text,n)=>`<section style="transform:rotate(${two?n?1:-2:-4}deg)">
    <article>
    <header>${syringe?'Single use':'Device label'} <small>STERILE &nbsp; EO</small></header>
    ${syringe?`<div class="plunger"></div><div class="tube"></div><div class="cap"></div>
      <div class="sticker">${i===19?'Disposable':'Pre-filled syringe'}
        <strong data-option ${n?'':'data-focus'}>${esc(text)}</strong>
        <div>Single use only</div>${barcode}</div>`:
    `<div class="info">${i===3?'Lead assembly':i===5?'Femoral component':i===24?'Surgical component':'Device identification'}</div>
     <div class="tag">${field}</div><strong data-focus>${esc(text)}</strong>
     ${barcode}<footer>REF &nbsp; S–8472 &nbsp; &nbsp; &nbsp; &nbsp; Do not use if package is damaged</footer>`}
    </article></section>`
  return `<div class="wraps w${i} ${syringe?'syringes':''} ${two?'two':''}">
  ${row(c.a,0)}${two?row(c.b,1):''}</div>`
}
