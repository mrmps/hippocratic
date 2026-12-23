// Cylindrical stock containers. Coordinates are local to the centre of each base.
let productSerial = 0
function products(c, i, type) {
  const drops = type === 'drops', vial = type === 'vial'
  const prefix = 'rx' + (++productSerial) + '-'
  const paint = key => 'url(#' + prefix + key + ')'
  const gradient = (key, stops, vertical = false) =>
    `<linearGradient id="${prefix + key}" ${vertical ? 'x2="0" y2="1"' : ''}>` +
    stops.split(' ').map(s => {
      const [offset, color, opacity = 1] = s.split('/')
      return `<stop offset="${offset}%" stop-color="#${color}" stop-opacity="${opacity}"/>`
    }).join('') + '</linearGradient>'
  const blur = n => `filter="${paint('blur' + n)}"`
  const shelf = Array.from({length:16}, (_, j) => {
    const x = j * 83 - 125, y = 55 + j % 3 * 19
    return `<g transform="translate(${x} ${y})">
      <rect width="72" height="165" rx="13" fill="${paint(j%4 ? 'plastic':'amber')}"/>
      <rect y="-20" width="72" height="35" fill="${['#457892','#ebf2ec','#f8faf8'][j%3]}"/>
      <rect y="56" width="72" height="85" fill="#f6f6f3"/>
      <rect y="60" width="72" height="24" fill="${j%5 ? '#8aafb3':'#ce8056'}"/>
    </g>`
  }).join('')
  function container(value, second) {
    const r = drops ? 139 : vial ? 168 : 177
    const shoulder = drops ? -345 : vial ? -346 : -449
    const neck = drops ? 74 : vial ? 87 : 149
    const cap = drops ? 99 : vial ? 109 : 198
    const y = drops ? -528 : vial ? -473 : -539
    const end = shoulder - (vial ? 58 : 34)
    const top = shoulder + 28, bottom = -52
    const color = drops ? '#224d74' : vial ? '#176165' : '#1e4966'
    const arc = (a,b) => `M${-r} ${a} q${r} 24 ${2*r} 0 v${b-a} q${-r} 24 ${-2*r} 0Z`
    const barcode = Array.from({length:52}, (_, n) =>
      `<rect x="${n * 3.5 - 91}" width="${[1,2.9,1.4,2.6,1,1,1.5][(n*n+n+3)%7]}" height="29"/>`).join('')
    const labelSize = i === 25 && second ? 18 : Math.min(drops ? 20 : i === 8 ? 23 : 30, (r*1.79) / (value.length * (value === value.toUpperCase() ? .68 : .53)))
    const labelY = top + (drops ? 97 : vial ? 111 : 131)
    return `<g transform="translate(${second ? 712 : 287} ${second ? 594 : 582})">
      <ellipse cx="55" cy="-5" rx="${r+70}" ry="34" fill="#142b34" opacity=".44" ${blur(19)}/>
      <ellipse cy="1" rx="${r-3}" ry="17" fill="#0b1f25" opacity=".8" ${blur(6)}/>
      <path d="M${-neck} ${end-12}V${shoulder-41} C${-neck} ${shoulder-19} ${-r} ${shoulder-38} ${-r} ${shoulder+10}
        V-30 Q${-r} -6 ${-r+16} -5 Q0 14 ${r-16} -5 Q${r} -6 ${r} -30 V${shoulder+10}
        C${r} ${shoulder-38} ${neck} ${shoulder-19} ${neck} ${shoulder-41} V${end-12}Z"
        fill="${paint(vial?'glass':drops?'plastic':'amber')}" stroke="#303335" stroke-opacity=".36"/>
      <path d="${arc(shoulder,shoulder+30)}" fill="${paint('shade')}" opacity=".54"/>
      <path d="M${-r+30} ${shoulder+4} Q${-r+36} ${shoulder-15} ${-neck+14} ${shoulder-19}" stroke="white" stroke-width="10" opacity=".67" fill="none" ${blur(6)}/>
      <path d="${arc(-44,-18)}" fill="${paint('shade')}" opacity=".6"/>
      <path d="${arc(-24,-21)}" fill="white" opacity=".45"/>
      ${vial ? `<path d="${arc(-40,-11)}" fill="${paint('glass')}" opacity=".54"/>
        <ellipse cy="-16" rx="151" ry="8" fill="none" stroke="#233532" stroke-width="4" opacity=".61"/>` : ''}
      <path d="${arc(top-1,bottom+2)}" fill="#222" opacity=".5"/>
      <path d="${arc(top,bottom)}" fill="#fffef9"/>
      <path d="${arc(top,top+40)}" fill="${color}"/>
      <g text-anchor="middle" font-family="Base, sans-serif" fill="#101c20">
        <text y="${top+38}" fill="#fff" font-size="17" letter-spacing="2">${drops?'SOLUTION':vial?'SINGLE VIAL':'PHARMACY'}</text>
        ${i===25 ? `<text y="${top+79}" font-size="24" font-weight="700">Heparin</text>` : ''}
        <text data-option y="${labelY}" font-size="${labelSize}" font-weight="${drops||i===8||i===25 ? 400 : 700}" ${second?'':'data-focus'}>${esc(value)}</text>
        <path d="M${-r+19} ${labelY+21} q${r-19} 12 ${2*r-38} 0" fill="none" stroke="#92a1a3"/>
        ${!drops && !vial ? `<text y="${labelY+60}" font-size="17">Rx only</text>
          <text y="${labelY+87}" font-size="15">Keep out of reach of children</text>` : ''}
        <g transform="translate(0 ${bottom-78})">${barcode}</g>
        <text y="${bottom-28}" font-family="monospace" font-size="13">LOT  4${second?7:2}C   EXP  09/28</text>
        <text y="${bottom-5}" font-size="12" letter-spacing="1.6">TRAINING SAMPLE</text>
      </g>
      <path d="${arc(top,bottom)}" fill="${paint('paper')}"/>
      <rect x="${-cap+3}" y="${end-12}" width="${cap*2-6}" height="19" rx="8" fill="#171c21" opacity=".5" ${blur(6)}/>
      <rect x="${-cap}" y="${y}" width="${cap*2}" height="${end-y}" rx="10" fill="${paint(vial?'metal':drops?'yellow':'plastic')}"/>
      ${vial ? `<rect x="-117" y="${y-19}" width="234" height="39" rx="9" fill="${paint('flip')}"/>
        <ellipse cy="${y-18}" rx="113" ry="6" fill="#64a3a8"/>`
        : `<rect x="${-cap+1}" y="${y+6}" width="${cap*2-2}" height="${end-y-23}" fill="${paint('ribs')}"/>`}
      <rect x="${-cap}" width="${cap*2}" y="${end-16}" height="15" rx="5" fill="${paint('shade')}" opacity=".57"/>
      <rect x="${-cap+4}" width="${cap*2-8}" y="${y+1}" height="4" rx="2" fill="white" opacity=".42"/>
    </g>`
  }
  return `<svg viewBox="0 0 1000 660" width="1000" height="660" style="display:block" xmlns="http://www.w3.org/2000/svg">
    <defs>
      ${[6,19].map(n=>`<filter id="${prefix}blur${n}" x="-100%" y="-200%" width="300%" height="500%"><feGaussianBlur stdDeviation="${n}"/></filter>`).join('')}
      ${gradient('plastic','0/9aabb2 5/c9d6d8 16/f3f8f6 28/ffffff 53/e2e9e8 73/c0cdcd 94/879999 100/b2bdbd')}
      ${gradient('yellow','0/b48507 12/ffdd1d 25/fff571 43/ffdf0f 67/f9c603 93/b98b07 100/d4a61b')}
      ${gradient('glass','0/254047 2/dae0dc 4/506969 9/c8e1df 15/f9ffff 18/aabfc1 29/e8f4f3 68/94aaab 77/f4ffff 84/63787a 92/bcd2cd 97/304347 100/e4eeea')}
      ${gradient('metal','0/526263 8/a8bab7 21/f2f5e8 34/cbd7d8 66/93a6a6 80/4f5d60 94/acb6af 100/697574')}
      ${gradient('flip','0/00393f 21/3b8283 33/2c7579 76/00363c 95/002229 100/487980')}
      ${gradient('amber','0/522109 3/8d3803 7/bf5207 13/eb8914 15/ffbe6b 21/f8a32d 26/c85700 53/a44202 78/6c2203 88/843208 94/c95908 100/4c1a00')}
      ${gradient('shade','0/000000/.62 15/ffffff/.32 51/ffffff/0 100/000000/.75',true)}
      ${gradient('paper','0/344852/.48 8/7997a1/.22 21/ffffff/.24 55/516869/.03 83/3d5058/.24 97/142025/.48 100/68848b/.38')}
      ${gradient('table','0/d6e1e4 33/95a8b1 45/b5c8ce 48/e2eded 80/c4d3d4 100/99b1ba',true)}
      <pattern id="${prefix}ribs" width="7" height="10" patternUnits="userSpaceOnUse"><rect width="3" height="10" fill="#132323" opacity=".22"/><rect x="3" width="1.7" height="10" fill="white" opacity=".51"/></pattern>
    </defs>
    <rect width="1000" height="660" fill="${paint('table')}"/>
    <g ${blur(19)}>${shelf}<rect x="-50" y="245" width="1100" height="32" fill="#576975"/></g>
    ${container(c.a,false)}${container(c.b,true)}
  </svg>`
}
