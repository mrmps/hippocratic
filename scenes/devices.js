function devices(c, i, type) {
  const a = esc(c.a)
  const steel = 'linear-gradient(90deg,#354449,#9aa7aa 8%,#f8ffff 17%,#cedadc 28%,#85959d 45%,#364349 68%,#172126 73%,#8c999e 85%,#dce4e8 95%,#46575f)'
  const glass = 'linear-gradient(90deg,#11272f82,#e3eff3a8 4%,#faffffdf 7%,#899da478 13%,#42637045 22%,transparent 38%,#fff3 60%,#eaffff78 76%,#fff9 78%,#ffffff18 85%,#31474d94 93%,#fff8 97%,#1b2e36ad)'
  const desk = 'linear-gradient(117deg,#eaf1ef,#bacbc9 66%,#859996)'
  const casing = 'inset 3px 5px 9px #fff9,inset -8px -10px 16px #162f4259,3px 9px 0 #233e49,8px 17px 0 #88979e,16px 32px 0 #65787f,23px 38px 21px #0923376b,65px 65px 67px #11273666'
  const background = `
    <div style="inset:-32px;filter:blur(14px);background:linear-gradient(112deg,#66787c,#e3e2d8 43%,#b5cdd6)">
      <div style="top:134px;width:1100px;height:170px;background:#728991;border-top:18px solid #91a5af;border-bottom:10px solid #37434e"></div>
      <div style="left:875px;top:115px;height:250px;width:135px;background:radial-gradient(circle,#1e383f 12%,#8f9d9e 14%,#eee 26%,#cbc5b9 29%);border-radius:25px"></div>
      <div style="top:490px;left:-60px;width:1130px;height:330px;border-radius:48%;background:linear-gradient(150deg,#dde9ec,#5e8799)"></div>
    </div>`
  function pump() {
    const label = ({0:'CONCENTRATION',7:'RATE UNITS',10:'INFUSION RATE',12:'BATTERY',13:'DAILY DOSE',15:'DOSE UNITS',18:'HOURLY RATE',23:'BOLUS',26:'RATE',27:'BOLUS'})[i]
    const value = i===26 ? a.slice(0,1)+'<span style="font-size:42px">'+a.slice(1)+'</span>' : a
    const keys = ['1','2','3','▲','4','5','6','▼','7','8','9','CLR','•','0','⌫','OK']
    return `${background}
      <div style="left:164px;top:-20px;height:710px;width:44px;background:${steel}"></div>
      <div style="left:76px;top:186px;height:135px;width:203px;background:linear-gradient(#556772,#30434e);border-radius:24px;box-shadow:0 7px 13px #0004"></div>
      <div style="left:66px;top:192px;height:120px;width:72px;background:repeating-linear-gradient(#344550 0 4px,#16212c 6px 9px);border-radius:20px;box-shadow:inset 0 15px 18px #fff3,inset 0 -21px 20px #0008"></div>
      <div style="left:654px;top:-225px;width:174px;height:1050px;border:10px solid #b6d7d999;border-radius:48%;transform:rotate(-14deg);box-shadow:inset 0 0 4px white,0 0 3px #254554"></div>
      <div style="left:220px;top:-52px;width:545px;height:805px;border-radius:69px;background:linear-gradient(117deg,#f7f6ec,#cdd3d1 63%,#aebdbf);box-shadow:${casing};transform:rotate(-2deg)">
        <div style="left:52px;top:85px;color:#366174;font:bold 18px Arial;letter-spacing:2px">A &nbsp;│&nbsp; INFUSION</div>
        ${['#3ab859','#828a74','#83786c'].map((color,n)=>`<div style="top:87px;right:${50+n*34}px;width:20px;height:13px;background:${color};border-radius:5px;box-shadow:0 1px 1px #fff,inset 2px 2px 4px #0007,${n?'0 0 0 transparent':'0 0 9px #6cff82'}"></div>`).join('')}
        <div style="left:39px;top:127px;width:464px;height:263px;background:linear-gradient(123deg,#394d57,#172b34);border-radius:24px;box-shadow:inset 1px 3px 4px #0008,0 2px 3px #fff">
          <div style="left:27px;top:22px;width:410px;height:219px;background:linear-gradient(132deg,#c4eef3,#96d2dd);box-shadow:inset 4px 5px 12px #001c2c91;border-radius:5px;color:#143743;text-shadow:1px 2px 2px #234f6655;text-align:center;font:bold 21px Base,Arial">
            <div style="top:15px;width:100%;padding-bottom:9px;border-bottom:2px solid #184454">${label}</div>
            <div style="top:56px;width:100%;line-height:110px;font-size:${i===23?30:i===15?42:i===7?35:77}px"><span data-focus>${value}</span>${i===7?' &nbsp;│&nbsp; <span data-option>'+esc(c.b)+'</span>':''}</div>
            <div style="bottom:0;width:100%;padding:10px 22px;box-sizing:border-box;background:#143746;color:#acdae2;font-size:17px;text-align:left"><span style="float:right">MENU &nbsp; ›</span>‹ &nbsp; BACK</div>
            <div style="inset:0;background:repeating-linear-gradient(0deg,#0001 0 1px,transparent 1px 3px),linear-gradient(125deg,#fff3 35%,transparent 36%)"></div>
          </div>
        </div>
        <div style="top:411px;left:40px;width:463px;height:316px;border-radius:20px;background:linear-gradient(137deg,#7798a7,#325b71);display:grid;grid-template-columns:repeat(4,1fr);gap:14px 18px;padding:20px;box-sizing:border-box;box-shadow:inset 0 3px 5px #102c4080">
        ${keys.map((k,n)=>`<span style="display:grid;place-items:center;font:bold ${n%4===3?20:29}px Arial;color:${n%4===3?'white':'#224154'};background:${n%4===3?'#345978':'#e8edeb'};border-radius:17px;box-shadow:inset 1px 3px 5px #fff6,inset -1px -3px 5px #17334544,0 4px 0 #29475b,2px 6px 5px #112c4380">${k}</span>`).join('')}
        </div>
      </div>`
  }
  function segmented(str) {
    const segments = ['1111110','0110000','1101101','1111001','0110011','1011011','1011111','1110000','1111111','1111011']
    return Array.from(str).map(ch=>{
      if(ch==='.') return '<span style="display:inline-block;width:11px;vertical-align:bottom;height:10px;background:radial-gradient(circle,#1a2821 3px,transparent 4px)"></span>'
      const mask = ch==='E'?'1001111':ch==='-'?'0000001':segments[ch]
      return `<svg width="${ch==='-'?49:61}" height="107" viewBox="0 0 60 110" style="vertical-align:bottom;overflow:visible">${['6,5 54,5','55,6 55,54','55,56 55,104','54,105 6,105','5,104 5,56','5,54 5,6','6,55 54,55'].map((p,n)=>`<polyline points="${p}" stroke="#131f18" stroke-width="8" opacity="${mask[n]==='1'?1:0.048}"/>`).join('')}</svg>`
    }).join('')
  }
  function meter(){
    return `
      <div style="inset:0;background:${desk}"></div>
      <div style="left:112px;top:158px;width:78px;height:524px;transform:rotate(22deg);background:${steel};border-radius:46px;box-shadow:16px 12px 20px #0004">
        <div style="width:100%;height:112px;border-radius:50px 50px 10px 10px;background:linear-gradient(90deg,#487790,#82a9bf,#1b4f69,#18364a);border-bottom:5px solid #253e4d"></div>
      </div>
      <div style="left:785px;top:40px;width:280px;height:210px;transform:rotate(19deg);background:repeating-linear-gradient(90deg,#fffd 0 1px,#cad4db 2px 3px);border:10px solid white;box-shadow:6px 9px 14px #30434950"></div>
      <div style="left:275px;top:32px;width:455px;height:655px;transform:rotate(-8deg);background:linear-gradient(132deg,#517a8c,#163448 38%,#0d2436);border-radius:40% 40% 34% 34% / 21% 21% 30% 30%;box-shadow:${casing}">
        <div style="left:182px;top:8px;width:91px;height:14px;border-radius:50%;background:#122431;box-shadow:0 1px 2px #fff4"></div>
        <div style="top:43px;width:100%;text-align:center;color:#d7e6eb;font:italic bold 20px Arial;letter-spacing:1px">Glucose</div>
        <div style="left:41px;top:94px;width:373px;height:336px;background:linear-gradient(130deg,#668196,#2c4757);border-radius:43px;box-shadow:inset 4px 5px 8px #06182bba,1px 2px 3px #fff5">
          <div style="left:16px;top:16px;width:341px;height:304px;border-radius:28px;box-shadow:inset 6px 8px 15px #081a1ecd;background:linear-gradient(124deg,#cbd1b7,#a1ae97 60%,#b4bda9);color:#1a251d;font:23px Base,Arial">
            <div style="top:23px;left:22px;right:22px;border-bottom:2px solid #36453b66;padding-bottom:10px"><span style="float:right">▰▰▱</span>08:46 &nbsp; 11 / 03</div>
            ${i===28?`<div style="left:31px;top:98px;width:275px;font-size:21px">LOGBOOK &nbsp; № 06<br><br><span style="float:right" data-focus>${a}</span>08:46<hr>Previous &nbsp; ◀</div>`:`
            <div data-focus aria-label="${a}" style="top:100px;width:100%;text-align:center;font-size:0;transform:skew(-4deg);filter:drop-shadow(2px 3px 1px #17241e36)">${c.typeset?'<span style="font-size:85px">'+a.split(' ')[0]+'</span>':segmented(a.split(' ')[0])}
              <div data-option style="right:35px;top:129px;font:bold 22px Arial">${i===4?'⚠':i===1?'':a.split(' ')[1]||'mmol/L'}</div>
            </div>`}
            <div style="inset:0;background:linear-gradient(122deg,#fff1,#fff2 35%,transparent 36%);border-radius:28px"></div>
          </div>
        </div>
        ${['◀','M','▶'].map((k,n)=>`<div style="top:${n===1?483:467}px;left:${70+n*109}px;width:91px;height:72px;text-align:center;font:bold 26px/72px Arial;background:linear-gradient(140deg,#f1f4ef,#9faeb3);color:#22455b;border-radius:48%;box-shadow:inset 1px 2px 3px white,2px 5px 1px #697980,6px 9px 11px #0008">${k}</div>`).join('')}
      </div>`
  }
  function scale(){
    return `
      <div style="inset:0;background:${desk}"></div>
      <div style="top:-111px;left:120px;width:990px;height:780px;transform:rotate(18deg);background:repeating-linear-gradient(90deg,#fff2 0 2px,transparent 2px 4px),repeating-linear-gradient(0deg,#fff2 0 2px,transparent 2px 4px),#bbd6e1;box-shadow:0 0 12px #0004"></div>
      <div style="left:-160px;top:214px;width:1020px;height:205px;transform:rotate(-13deg);background:linear-gradient(#70888d,#fff8 6%,#edfaff85 14%,#def3f680 50%,#f4faffb8 77%,#99a8b5a8 88%,#fff9 95%,#4f6b72);box-shadow:1px 30px 25px #20364166;border-radius:12px">
        <div style="left:88px;top:15px;width:556px;height:65px;background:repeating-linear-gradient(90deg,#17272b 0 4px,transparent 4px 50px)"></div>
        <div style="left:88px;top:15px;width:556px;height:91px;background:repeating-linear-gradient(90deg,#17272b 0 5px,transparent 5px 250px)"></div>
        <div data-focus style="top:108px;left:548px;font:bold 48px Base,Arial;color:#131e21">${a}</div>
        <div style="left:730px;top:12px;width:290px;height:180px;background:linear-gradient(#a6b1b8,#fff,#aabbc5,#f2f6fc,#87989f);box-shadow:40px 2px 0 #adc1c6"></div>
        <div style="left:681px;top:8px;width:90px;height:186px;background:linear-gradient(#0c1819,#525d60,#12181b 59%,#35434b,#071013);border-radius:14px;border-left:16px solid #17232b;border-right:12px solid #17232b"></div>
        <div style="left:970px;top:-80px;width:46px;height:365px;background:${glass};border-radius:14px"></div>
        <div style="inset:0;background:linear-gradient(#fff1,#fff7 12%,transparent 18%,#fff2 53%,transparent 68%,#fff5 83%,transparent 90%)"></div>
      </div>`
  }
  function flow(){
    return `${background}
      <div style="top:-20px;left:288px;height:760px;width:409px;background:#819a9b88;box-shadow:25px 21px 36px #1a2f3550">
        <div style="left:25px;top:0;width:355px;height:550px;background:linear-gradient(90deg,#9eb1ae,#e3e9e2 43%,#fefbf1,#b8c2c0)"></div>
        <div style="left:97px;width:103px;height:515px;background:${glass};box-shadow:0 0 9px #40565c62">
          <div style="top:290px;left:9px;width:83px;height:83px;border-radius:50%;box-shadow:0 10px 12px #0005;background:radial-gradient(circle at 30% 23%,white,#99a3a6 16%,#17242d 49%,#526068 66%,#090f11)"></div>
        </div>
        <div style="left:69px;top:27px;height:433px;width:157px;background:repeating-linear-gradient(#182429 0 3px,transparent 3px 75px)"></div>
        <div data-focus style="top:295px;left:236px;font:bold 53px Base,Arial;color:#0d191c">${a}</div>
        <div style="left:237px;top:396px;color:#283837;font:bold 28px Arial">L/min</div>
        <div style="inset:0;background:${glass}"></div>
        <div style="top:484px;width:100%;height:220px;background:${steel};border-top:10px solid #384347;box-shadow:inset 0 12px 6px #0003"></div>
        <div style="top:540px;left:34px;height:226px;width:340px;border-radius:57px;background:repeating-linear-gradient(90deg,#0002 0 5px,#fff1 7px 11px),linear-gradient(90deg,#06332f,#3f9577,#006251,#03332e);box-shadow:inset 0 10px 18px #fff5,10px 0 19px #0005"></div>
      </div>`
  }
  return `<style>.device-scene,.device-scene div{position:absolute}</style><div class="device-scene" style="inset:0;overflow:hidden;font:16px Arial;text-align:left">${({pump,meter,flow,scale})[type]()}</div>`
}
