// All values outside the transcription are fictional workstation chrome.
function workstation(c, i, type) {
  const label=esc(c.field)
  const sample=`<span data-focus style="font-family:Base,Arial,sans-serif;white-space:nowrap">${esc(c.a)}</span>`
  const frame=(css,content)=>`<style>
    .ws,.ws *{box-sizing:border-box;text-align:left;line-height:normal;letter-spacing:normal}
    .ws{position:absolute;inset:0;overflow:hidden;font:16px Arial,sans-serif;color:#203344;background:linear-gradient(130deg,#aebdbf,#d2d9d7 58%,#83989e)}
    .ws-screen{position:absolute;inset:14px 20px 19px;background:#f1f5f8;border:15px solid #20262c;border-bottom-width:24px;border-radius:14px;box-shadow:0 0 0 2px #43484c,1px -3px 0 #858889,6px 14px 15px #051b2799}
    .ws-screen:after{content:"";position:absolute;bottom:-15px;right:23px;width:7px;height:4px;background:#8bcfb7;box-shadow:0 0 6px #64d89e}
    .ws-bar{display:flex;align-items:center;gap:28px;padding:0 16px;height:42px;background:linear-gradient(#266293,#144572);color:white;font-size:15px}
    .ws-bar>*:last-child{margin-left:auto}
    .ws-caption{height:28px;position:absolute;bottom:0;left:0;right:0;padding:6px 15px;background:#344e63;color:#e8f1f7;font-size:13px}
    ${css}</style><div class="ws"><div class="ws-screen">${content}</div></div>`
  if(type==='pacs'){
    // Simulate a CT quality-control phantom, with no patient image.
    const phantom=`<svg viewBox="0 0 440 440" width="100%" height="100%">
      <defs>
        <radialGradient id="disc"><stop stop-color="#a8a8a8"/><stop offset=".93" stop-color="#939393"/><stop offset="1" stop-color="#bfbfbf"/></radialGradient>
        <filter id="noise"><feTurbulence baseFrequency=".68" numOctaves="3"/><feColorMatrix type="saturate" values="0"/></filter>
      </defs>
      <circle cx="220" cy="220" r="198" fill="#222" stroke="#eee" stroke-width="5"/>
      <circle cx="220" cy="220" r="191" fill="url(#disc)" stroke="#666" stroke-width="3"/>
      ${['#171717','#696969','#fdfdfd','#b9b9b9','#545454','#e6e6e6','#949494','#404040'].map((color,n)=>
        `<g transform="rotate(${n*45} 220 220)"><circle cx="220" cy="78" r="26" fill="${color}" stroke="#c0c0c0"/><circle cx="220" cy="29" r="3" fill="#0e0e0e"/></g>`).join('')}
      <circle cx="220" cy="220" r="25" fill="#7a7a7a" stroke="#bbb"/>
      <circle cx="220" cy="220" r="183" filter="url(#noise)" opacity=".29"/>
      <path d="M195 220h50M220 195v50" stroke="#ffa"/>
    </svg>`
    return frame(`
      .ws{background:#202833}.ws-screen{background:#030507;color:#ccc}
      .ws-bar{background:linear-gradient(#4c535a,#23282d);border-bottom:1px solid #697278}
      .ws-tray{position:absolute;top:42px;bottom:28px;width:157px;background:#20262b;padding:12px;font-size:14px}
      .ws-thumb{margin:12px 0 6px;background:#000;height:114px;border:1px solid #6b7377}
      .ws-tray .ws-thumb:first-child{border:2px solid #e2b652}
      .ws-view{position:absolute;inset:42px 0 28px 157px;border:1px solid #a79762;overflow:hidden}
      .ws-overlay{position:absolute;top:16px;left:15px;color:#ffed9f;font:16px/1.55 monospace}
      .ws-overlay [data-focus]{font-size:20px}
      .ws-caption{background:#262d32}
    `,`<div class="ws-bar"><b>Imaging viewer</b><span>Worklist</span><span>Layout ▾</span><span>Pan</span><span>Zoom</span><span>Window ▾</span><span>Measure</span><span>Training</span></div>
    <div class="ws-tray">Study browser<div>
      ${['Axial','Reconstruction','Reference'].map((name,n)=>`<div class="ws-thumb" style="filter:brightness(${1-n*.2})">${phantom.replaceAll('disc','disc'+n).replaceAll('noise','noise'+n)}</div>${name}`).join('')}</div></div>
    <div class="ws-view">${phantom}
      <div class="ws-overlay">${label}<br>${sample}<br>CT &nbsp; AXIAL</div>
      <div style="position:absolute;right:14px;top:16px;font:15px monospace">QA PHANTOM</div>
      <div style="position:absolute;left:14px;bottom:14px;color:#ffed9f;font:15px monospace">Series 01 &nbsp; Im 01</div>
    </div><div class="ws-caption">Connected &nbsp; | &nbsp; Local archive &nbsp; | &nbsp; Read only</div>`)
  }
  const inv=type==='inventory', labs=type==='results'
  const title=inv?'Device tracking':labs?'Point of care results':'Medication administration'
  const side=inv?['Dashboard','Receipts','Item details','Storage','Returns','Audit trail']:['Summary','Orders','Results','Medications','Notes','History']
  const rows=inv?[['Record','Receiving'],['Location','Central supply'],[label,sample],['Verification','Pending'],['Disposition','—']]:
    labs?[[label,sample,'Meter','Received'],['Comments','—','—','—']]:
    [[label,sample,'Pending','—'],['Instructions','—','—','—'],['Comments','—','—','—']]
  const headers=inv?['Attribute','Scanned value']:labs?['Test','Result','Source','Status']:['Order detail','Recorded text','Review','Initials']
  const table=[headers,...rows].map((r,n)=>`<div class="ws-row" style="${n===(inv?3:1)?'background:#fff9dc':''}">${r.map(s=>`<div>${s}</div>`).join('')}</div>`).join('')
  return frame(`
    .ws-links{position:absolute;top:42px;bottom:28px;width:169px;background:#dce6ed;border-right:1px solid #a3b7c7}
    .ws-links div{padding:13px;border-bottom:1px solid #c0cfdc}
    .ws-body{position:absolute;inset:42px 0 28px 169px;padding:20px}
    .ws-tab{font-size:22px;color:#1d527d;margin-bottom:18px}
    .ws-tools{display:flex;gap:32px;padding:11px;background:#dceaf4;border:1px solid #adc3d2;margin-bottom:14px}
    .ws-table{background:white;border:1px solid #adbcc9;height:307px}
    .ws-row{display:grid;grid-template-columns:${inv?'230px auto':'172px auto 110px 104px'};border-bottom:1px solid #c1cbd1}
    .ws-row>div{padding:13px 12px;border-right:1px solid #d1d9df}
    .ws-row:first-child{background:linear-gradient(white,#d3e1eb);font-size:14px}
    .ws-row:first-child>div{padding:8px 12px}
    .ws-row [data-focus]{font-size:18px;color:#07111a}
    ${inv?'.ws-bar{background:linear-gradient(#316c72,#215054)}':''}
  `,`<div class="ws-bar"><b>${inv?'Supply management':'Clinical desktop'}</b><span>File</span><span>View</span><span>Tools</span><span>Help</span><span>Training environment</span></div>
    <div class="ws-links">${side.map((s,n)=>`<div style="${n===(inv||labs?2:3)?'background:#32638b;color:white':''}">${s}</div>`).join('')}</div>
    <div class="ws-body"><div class="ws-tab">${title}</div>
      <div class="ws-tools">${(inv?['Scan history','Current item ▾','Print label']:labs?['Today ▾','All results ▾','Trend view']:['Today ▾','All orders ▾','Administration history']).map(t=>`<span>${t}</span>`).join('')}</div>
      <div class="ws-table">${table}</div>
      <div style="margin-top:14px;color:#397098">▸ &nbsp; Additional information</div>
    </div><div class="ws-caption">Connected &nbsp; | &nbsp; Training database &nbsp; | &nbsp; Read only</div>`)
}
