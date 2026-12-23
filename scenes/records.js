// All surrounding UI, forms and identifiers are fictional training props.
function records(c, i, type) {
  const a = esc(c.a), b = esc(c.b)
  const field = c.field || ({
    31:'Medication / strength',32:'Dose',33:'Units',34:'Units',35:'Strength',36:'Dose',37:'Dose',
    38:'Strength',39:'Medication / strength',40:'Dose',41:'Dose',42:'Frequency',43:'Frequency',
    44:'Parameter',45:'Parameter',46:'Change',47:'Units'
  })[i] || 'Medication'
  const grain = (amount, size) => `<div style="position:absolute;inset:0;pointer-events:none;opacity:${amount};mix-blend-mode:multiply;background:url(&quot;data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Cfilter id='g'%3E%3CfeTurbulence baseFrequency='${size}' numOctaves='3' stitchTiles='stitch' type='fractalNoise'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23g)'/%3E%3C/svg%3E&quot;)"></div>`
  const wrap = (css,body) => `<style>
    .rx-demo,.rx-demo *{box-sizing:border-box;line-height:normal;letter-spacing:normal;text-align:left}
    .rx-demo{position:absolute;inset:0;overflow:hidden;font:16px Arial,sans-serif;color:#1a2532}
    .rx-demo [data-focus],.rx-demo .rx-alt{font-family:Base,Arial,sans-serif;color:#0c1014;white-space:nowrap}
    ${css}
    </style><div class="rx-demo">${body}</div>`
  if(type==='film') {
    const fingers = [-18,-7,4,15].map((angle,k) => {
      const length = [96,113,103,81][k]
      return `<g transform="translate(${-155+k*103} ${[252,230,249,309][k]}) rotate(${angle})">
        <path d="M-44 70 Q-46 -${2*length+6} -33 -${2*length+29} Q-2 -${2*length+72} 34 -${2*length+30} Q48 -${2*length+9} 43 72" fill="#c2e5ff" opacity=".18"/>
        ${[[0,0,length*2],[0,-length-7,length],[0,-length*1.7-14,length*.7],[0,-length*2.16-21,length*.46]].map(([,y,h]) =>
          `<path transform="translate(0 ${y})" d="M-27 4 Q-29 0 0 0 T27 5 C30 28 2 ${h*.15} 25 ${h-14} Q30 ${h} 0 ${h} T-25 ${h-15} C-4 ${h*.27} -27 30 -27 4" fill="url(#rx-bone)" stroke="#b9d4da" stroke-width="3"/>`
        ).join('')}</g>`
    }).join('')
    return wrap(`
      .rx-demo{background:linear-gradient(100deg,#acc6ca,#fff 30%,#e9fcfd)}
      .rx-film{position:absolute;inset:24px 54px -90px 69px;background:radial-gradient(ellipse at 76% 56%,#2c404c,#071420 63%,#182634);transform:rotate(-1deg);overflow:hidden;box-shadow:0 6px 15px #1229}
      .rx-film [data-focus]{color:#101922;letter-spacing:var(--film-spacing,normal);font-size:24px}
    `,`<div class="rx-film">
      <svg width="870" height="720" style="filter:blur(3px)"><defs><linearGradient id="rx-bone"><stop stop-color="#daf7ff"/><stop offset=".5" stop-color="#6b8288"/><stop offset="1" stop-color="#edfaff"/></linearGradient></defs>
      <g transform="translate(495 210) scale(1.48) rotate(10)" opacity=".75"><ellipse cy="428" rx="208" ry="215" fill="#c2e5ff" opacity=".23"/>${fingers}</g></svg>
      <div style="position:absolute;left:18px;top:18px;padding:10px 15px;background:#d3dfe2;color:#14212d;font:16px monospace">RADIOLOGY &nbsp; AP<br><span data-focus>${a}</span> &nbsp; 1/1<br>DEMO &nbsp; 09:47</div>
      <div style="position:absolute;top:208px;left:92px;color:#dfedf0;font:bold 54px Arial">R</div>
      <div style="position:absolute;inset:0;background:linear-gradient(125deg,#fff2,transparent 45%,#fff1 67%,transparent 73%)"></div>
      </div>${grain(.34,.71)}`)
  }
  if(type==='paper'||type==='fax') {
    const fax=type==='fax'
    const value=fax && i===35 ? a.replace('.', '<span style="opacity:.29">.</span>') : a
    return wrap(`
      .rx-demo{background:linear-gradient(115deg,#c4d0d1,#617177)}
      .rx-pad{position:absolute;top:-72px;left:92px;width:778px;height:1000px;padding:36px;background:#415562;border-radius:25px;box-shadow:0 0 0 3px #1d343e,9px 18px 24px #162c35aa;transform:rotate(-4deg)}
      .rx-sheet{background:linear-gradient(119deg,#fffef8,#efeee9 78%,#dfded8);height:100%;padding:59px 44px;box-shadow:1px 2px 3px #1117,4px 5px #d3d3cf,6px 9px #faf9f6,9px 12px 8px #101a1e99;transform:rotate(1deg);color:#191e24}
      .rx-sheet>div{display:flex;justify-content:space-between;align-items:center}
      .rx-sheet .rx-line{display:grid;grid-template-columns:155px auto 105px;min-height:55px;border-bottom:1px solid #545454}
      .rx-sheet [data-focus]{font-size:24px}
      .rx-pen{position:absolute;top:196px;left:910px;width:35px;height:480px;transform:rotate(12deg);background:linear-gradient(90deg,#041835,#274f88 25%,#98b8d8 33%,#183660 42%,#051225 88%,#264778);box-shadow:8px 8px 8px #17263099;border-radius:9px}
      .rx-pen:before,.rx-pen:after{content:'';position:absolute;background:linear-gradient(90deg,#525456,#fff 31%,#939698 50%,#33373e 85%,#bbb);border-radius:3px}
      .rx-pen:before{inset:30px 9px auto 14px;height:127px;box-shadow:3px 2px 4px #000}
      .rx-pen:after{top:202px;width:100%;height:12px}
      ${fax?`.rx-sheet{font-family:monospace;filter:grayscale(1) blur(.58px) contrast(1.15)}
      .rx-sheet:after{content:'';position:absolute;inset:0;background:repeating-linear-gradient(0deg,#0002 0px,transparent 1px,transparent 3px),linear-gradient(90deg,transparent 79%,#1112 79.2%,transparent 79.4%)}`:''}
    `,`<div class="rx-pad"><div class="rx-sheet">
      <div style="font:16px monospace;margin-bottom:32px">${fax?'FAX RX &nbsp; 08:31 &nbsp; FROM PHARMACY':'PHARMACY &nbsp; / &nbsp; RECORDS'}<span>PAGE 01/01</span></div>
      <div style="border-bottom:4px solid;padding-bottom:12px"><strong style="font-size:29px">Medication order</strong><span>TRAINING COPY</span></div>
      <div style="margin:16px 0 34px">Patient &nbsp; ____________________ <span>Unit &nbsp; _______</span><span>Date &nbsp; ____________</span></div>
      <div class="rx-line" style="background:#191c20;color:white;min-height:32px;padding-left:6px"><span>Order field</span><span>Transcription</span><span>Initials</span></div>
      <div class="rx-line"><span>Time</span><span>08:30</span>_______</div>
      <div class="rx-line"><span>${field}</span><span><span data-focus>${value}</span></span>_______</div>
      <div class="rx-line"><span>Comments</span><span></span>_______</div>
      <div class="rx-line"><span>Review</span><span>□ &nbsp; Verified &nbsp; □ &nbsp; Clarify</span>_______</div>
      <div style="margin-top:70px">Signature &nbsp; ____________________ <span>Time &nbsp; ____________</span></div>
      ${fax?grain(.53,.48):''}
      </div></div><div class="rx-pen"></div>${grain(.18,.8)}`)
  }
  const list=type==='ehr',narrow=list&&i===29
  const rows = list ? [a,b] : ['08:30',a,'Pending verification','Pharmacy']
  return wrap(`
    .rx-demo{background:linear-gradient(125deg,#bbc6c6,#819798);font:15px Arial;color:#19354c}
    .rx-monitor{position:absolute;inset:18px 18px 21px;padding:16px 16px 32px;background:linear-gradient(164deg,#404347,#15181a 62%,#292d30);border-radius:11px;box-shadow:inset 1px 2px 3px #fff4,0 1px 3px #000,3px 12px 18px #0b131699}
    .rx-monitor:after{content:'';position:absolute;right:63px;bottom:14px;width:8px;height:3px;background:#94e690;box-shadow:0 0 5px #a6ef85}
    .rx-window{position:relative;height:100%;background:#e9f0f5;border:2px solid #000;overflow:hidden}
    .rx-window:after{position:absolute;content:'';inset:0;pointer-events:none;background:linear-gradient(130deg,#e7f4ff24,transparent 45%,#fff1 91%,transparent),repeating-linear-gradient(0deg,#204a7010 0px,transparent 1px,transparent 3px)}
    .rx-top,.rx-banner,.rx-actions{display:flex;align-items:center;gap:24px;padding:0 15px}
    .rx-top{height:35px;background:linear-gradient(#306ba2,#154d82);color:white;font-size:14px}
    .rx-banner{background:#c7dfed;height:59px;border-bottom:1px solid #84a9c6}
    .rx-side{position:absolute;width:169px;background:#e4ebf1;top:94px;bottom:24px;border-right:1px solid #acbac9}
    .rx-side>div{padding:9px 12px;border-bottom:1px solid #c5ced6}
    .rx-content{margin-left:169px;padding:14px 17px;background:#f8fafb;height:100%}
    .rx-entry{display:grid;align-items:center;grid-template-columns:${list?(narrow?'45px 116px 205px 165px auto':'45px 300px 130px 125px auto'):'204px auto'};height:39px;border-bottom:1px solid #c9d5df;background:white}
    .rx-entry>span{padding:0 9px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:17px}
    .rx-entry:first-child{background:linear-gradient(#eff5fa,#d5e1ec);height:29px}
    .rx-entry:first-child>span{font-size:14px;border-right:1px solid #b5c4d2}
    .rx-actions{gap:9px;justify-content:end;margin:14px 0;padding:0}
    .rx-actions span{padding:5px 19px;border:1px solid #8d9cac;border-radius:3px;background:linear-gradient(white,#dee6ee)}
  `,`<div class="rx-monitor"><div class="rx-window">
    <div class="rx-top"><strong>✚ &nbsp; Clinical desktop</strong><span>File</span><span>View</span><span>Tools</span><span>Help</span><span style="margin-left:auto">Training environment &nbsp; &nbsp; | &nbsp; &nbsp; 08:34</span></div>
    <div class="rx-banner"><span style="font-size:21px;font-weight:bold">Demo chart</span><span>Inpatient<br>General medicine</span><span>Allergies<br>Unverified</span><span>Encounter<br>Training</span><span style="margin-left:auto">▣ &nbsp; Patient list &nbsp; &nbsp; ▾</span></div>
    <div class="rx-side">${['Chart review','Summary','Notes','Results','Medications','Orders','Administration','Flowsheets','Care plan','Discharge'].map((word,j)=>`<div style="${j===(list?5:4)?'color:white;background:#25699e;font-weight:bold':''}">› &nbsp; ${word}</div>`).join('')}</div>
    <div class="rx-content"><div style="font-size:22px;color:#145783;margin-bottom:11px">${list?(narrow?'Medication reconciliation':'New medication order'):'Medication history'}</div>
    <div style="background:#e1edf6;padding:8px 12px;border:1px solid #bdccda">${list?(narrow?'Imported medications &nbsp; ▾':'Search &nbsp; <span style="display:inline-block;background:white;border:1px solid #6b9ec9;width:250px;padding:3px 8px">All medications &nbsp; ▾</span> &nbsp; &nbsp; ◉ Formulary &nbsp; ○ All'):'Record details &nbsp; &nbsp; | &nbsp; &nbsp; Order history &nbsp; &nbsp; | &nbsp; &nbsp; Audit trail'}</div>
    <div style="border:1px solid #b8c8d5;background:white;height:216px;margin-top:10px">
      <div class="rx-entry">${(list?['','Medication ▴','Type','Source','Status']:['Field','Recorded value']).map(x=>'<span>'+x+'</span>').join('')}</div>
      ${rows.map((x,j)=>`<div class="rx-entry">${list?'<span>○</span>':'<span>'+['Time',field,'Status','Review by'][j]+'</span>'}<span ${narrow&&j===0?'data-focus':''}><span ${list?'data-option':''} ${!narrow&&j===(list?0:1)?'data-focus':'class="rx-alt"'}>${x}</span></span>${list?'<span>Medication</span><span>'+(narrow?'Import':'Catalog')+'</span><span>Active</span>':''}</div>`).join('')}
    </div>
    <div class="rx-actions"><span style="opacity:.6">${list?'Select':'Verify'}</span><span>Cancel</span></div>
    <div style="border-top:1px solid #b8c8d5;padding:9px 0;color:#426588">▸ &nbsp; Additional information</div></div>
    <div style="position:absolute;bottom:0;padding:5px 14px;width:100%;background:#214968;color:white;font-size:13px">Connected &nbsp; | &nbsp; TRAIN &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; Read only</div>
  </div></div>`)
}
