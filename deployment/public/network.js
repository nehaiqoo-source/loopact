let serial = 0

// The input order is the trade order. Each arc carries its provider's color.
export function network(people, seconds, onSelect) {
  const id = 'orbit' + (++serial)
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('viewBox', '0 0 640 450')
  svg.setAttribute('id', id)
  svg.setAttribute('aria-label', 'Skill exchange network')
  svg.setAttribute('role', 'group')
  svg.style.cssText = 'display:block;width:100%;height:100%;font-family:Geist,Inter,system-ui,sans-serif'
  const many = people.length === 3
  const positions = people.length===5?[[320,60],[100,160],[170,350],[470,350],[540,160]]:people.length===4?[[140,95],[140,320],[500,320],[500,95]]:many ? [[320,74],[116,304],[524,304]]
    : people.length === 2 ? [[131,214],[509,214]] : [[320,194]]
  const controls = people.length>=4?positions.map(([x,y],i)=>{const [a,b]=positions[(i+1)%people.length];return [(x+a)/2,(y+b)/2]}):many ? [[133,112],[320,480],[507,112]] : [[320,26],[320,436]]
  const colors = ['#5ef2b8','#b69bff','#ffc073','#6acaff','#ff91aa']
  const motion = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const escape = value => String(value ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&apos;')
  const parts = [`<defs>
    <style>
    #${id} [role=button] {cursor:pointer;outline:none}
    #${id} .ring {transition:stroke-width 150ms, r 150ms}
    #${id} [role=button]:is(:hover,:focus-visible) .ring {stroke-width:3.5px;r:47px}
    </style>
    <filter id="${id}glow" x="-200%" y="-200%" width="500%" height="500%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="5"/></filter>
    <clipPath id="${id}clip"><circle r="38"/></clipPath>
    ${colors.map((color,i)=>`<radialGradient id="${id}halo${i}"><stop stop-color="${color}" stop-opacity=".32"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient>`).join('')}
    </defs>
    <g fill="none" stroke="#9cb3cf" stroke-opacity=".105" transform="translate(320 227)">
      <circle r="145"/><circle r="205" stroke-dasharray="2 6"/><circle r="268"/>
      <circle r="270" stroke-width="5" stroke-dasharray="1 23"/>
    </g>`]
  if (!people.length) parts.push('<text x="320" y="230" text-anchor="middle" fill="#bcc8d2" font-size="18">Waiting for a compatible trade</text>')
  if (people.length>1) people.forEach((person,i) => {
    const [x,y] = positions[i], [tx,ty] = positions[(i+1)%people.length]
    const [cx,cy] = controls[i], color = colors[i]
    const path = `M${x} ${y} Q${cx} ${cy} ${tx} ${ty}`
    const coord = (a,b,c,t) => (1-t)**2*a + 2*t*(1-t)*b + t*t*c
    const at = t => `${coord(x,cx,tx,t)} ${coord(y,cy,ty,t)}`
    const midpoint=people.length<4?at(.5):(
      people.length===5?['178 80','165 265','320 350','475 265','462 80']:['140 213','320 320','500 213','320 95'])[i]
    const t = many ? (i === 1 ? .735 : .76) : .74
    const angle = Math.atan2((1-t)*(cy-y)+t*(ty-cy),(1-t)*(cx-x)+t*(tx-cx))*180/Math.PI
    const rawLabel = person.offer === 'Launch video' && Number(seconds)>0 ? `${seconds}s launch video` : String(person.offer || 'Offer')
    const label=rawLabel.length>20?rawLabel.slice(0,19)+"…":rawLabel
    const w = Math.max(124,Math.min(205, label.length*7.3 + 42))
    parts.push(`<path d="${path}" fill="none" stroke="${color}" stroke-opacity=".19" stroke-width="8" filter="url(#${id}glow)"/>
      <path d="${path}" fill="none" stroke="${color}" stroke-opacity=".75" stroke-width="1.7"/>
      <g transform="translate(${at(t)}) rotate(${angle})"><path d="M-6 -6 L3 0 -6 6" fill="none" stroke="${color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></g>
      ${motion ? `<g><animateMotion path="${path}" dur="4.8s" begin="-${i*1.3+1}s" repeatCount="indefinite"/>
        <circle r="7" fill="${color}" filter="url(#${id}glow)"/><circle r="3.3" fill="#fff" stroke="${color}" stroke-width="1.7"/></g>` : ''}
      <g transform="translate(${midpoint})">
        <rect x="${-w/2}" y="-16" width="${w}" height="32" rx="16" fill="#101519" stroke="${color}" stroke-opacity=".55"/>
        <rect x="${-w/2}" y="-16" width="${w}" height="32" rx="16" fill="${color}" opacity=".055"/>
        <text text-anchor="middle" y="5" fill="${color}" font-size="14.5" font-weight="550">${escape(label)}</text>
      </g>`)
  })
  people.forEach((person,i)=>{
    const [x,y] = positions[i], color=colors[i]
    const full = String(person.name || person.id || 'Member').trim() || 'Member'
    const chars = Array.from(full)
    const name = escape(chars.length > 16 ? chars.slice(0,15).join('') + '…' : full)
    const initials = escape(full.split(/\s+/).slice(0,2).map(w=>Array.from(w)[0]).join('').toUpperCase())
    const source = ['ankit','sara','alex','riya'].includes(person.id) ? person.id : null
    parts.push(`<g transform="translate(${x} ${y})" role="button" tabindex="0" aria-label="View ${name}">
      <circle r="88" fill="url(#${id}halo${i})"/>
      <circle r="57" fill="none" stroke="${color}" opacity=".19" stroke-dasharray="2 5"/>
      <circle r="50" fill="none" stroke="${color}" opacity=".28"/>
      <circle r="43" class="ring" fill="#101419" stroke="${color}" stroke-width="2"/>
      <circle r="38" fill="#252d34"/>
      <text text-anchor="middle" y="8" fill="${color}" font-size="25">${initials}</text>
      ${source ? `<image href="/${source}.jpg" x="-38" y="-38" width="76" height="76" clip-path="url(#${id}clip)" preserveAspectRatio="xMidYMid slice"/>` : ''}
      <circle cx="31" cy="29" r="7" stroke="#101419" stroke-width="3" fill="${color}"/>
      <text text-anchor="middle" y="73" fill="#f5f7fb" stroke="#101419" stroke-width="5" paint-order="stroke" font-size="${chars.length>11?14:17}" font-weight="600">${name}${((person.isMe ?? (person.id==='ankit')) && full!=='You') ? '<tspan fill="#a5afb9" font-size="14" font-weight="450"> (you)</tspan>' : ''}</text>
    </g>`)
  })
  svg.innerHTML = parts.join('')
  svg.querySelectorAll('[role=button]').forEach((node,i)=>{
    const open = ()=>onSelect(people[i])
    node.addEventListener('click',open)
    node.addEventListener('keydown',e=>{
      if (e.key==='Enter'||e.key===' ') {e.preventDefault();open()}
    })
  })
  return svg
}
