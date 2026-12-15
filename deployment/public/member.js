import {hourCheck} from './fairness.js'
import {network} from './network.js'
const $=q=>document.querySelector(q),root=$('#app'),modal=$('dialog')
let s,busy=false
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const action=(id,text,cls='')=>`<button type="button" class="${cls}" data-a="${id}">${text}</button>`
const field=(name,label,value='',type='text',attrs='')=>`<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" required ${attrs}></label>`
$('#me').remove()
$('.accountLink').remove()
$('.demo').textContent='ASI Wallet'
function error(e){
 const o=modal.open?modal.querySelector('output'):$('#notice')
 o.textContent=e.message
 if(o.id==='notice')setTimeout(()=>o.textContent='',5000)
}
async function api(path,data,file){
 const r=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':file?'application/octet-stream':'application/json'},body:file||JSON.stringify(data)}:{})
 const j=await r.json()
 if(!r.ok){if(r.status===401 && location.hash==='#home')location.hash='signin';throw Error(j.error)}
 return j
}
function login(){
 root.innerHTML=`<section class="auth">
  <img src="/logo.svg" width="45" alt="">
  <h1>Sign in to Loopact</h1>
  <p>Use the ASI Wallet browser extension to open your personal workspace.</p>
  <p>Review and sign the one-time Loopact message in your wallet. Sign-in moves no funds and requires no payment.</p>
  <button type="button" id="connect" class="primary">Sign in with ASI Wallet</button>
  <output id="wallet-status" aria-live="polite"></output>
  <div id="install" hidden><a href="https://superintelligence.io/products/asi-wallet/" target="_blank" rel="noopener noreferrer">Get ASI Wallet ↗</a></div>
  <a href="/workspace.html">Try the demo without a wallet</a>
 </section>`
 const button=$('#connect'),status=$('#wallet-status')
 button.onclick=async()=>{
  const wallet=window.fetchBrowserWallet?.wallet
  const chain='fetchhub-4'
  $('#install').hidden=true
  status.className=''
  if(!wallet?.enable || !wallet?.signing?.getCurrentKey || !wallet?.signing?.signArbitrary){
   status.textContent='ASI Wallet is unavailable. Install or enable the extension in your browser, then reload this page.'
   $('#install').hidden=false
   return
  }
  button.disabled=true
  try{
   status.textContent='Open ASI Wallet and allow access to your address.'
   await wallet.enable(chain)
   const {bech32Address:address}=await wallet.signing.getCurrentKey(chain)
   if(!address)throw Error('No wallet address available.')
   status.textContent='Requesting a one-time sign-in message…'
   const {message}=await api('auth',{action:'challenge',address})
   if(typeof message!=='string'||!message.includes(address))throw Error('Invalid wallet challenge.')
   status.textContent='Review the sign-in message in ASI Wallet.'
   const signature=await wallet.signing.signArbitrary(chain,address,message)
   if(!signature?.pub_key||!signature.signature)throw Error('Signature missing.')
   status.textContent='Verifying your signature…'
   const result=await api('auth',{action:'verify',address,signature})
   if(result.ok!==true)throw Error('Sign-in failed.')
   if(location.hash==='#manager'){location.href='/deals.html';return}
   location.hash='home'
  }catch(e){
   status.className='error'
   status.textContent=/reject|denied|cancel/i.test(e.message)?'Sign-in cancelled. You can try again.':'Could not sign in. Check your wallet and connection, then try again.'
  }finally{button.disabled=false}
 }
}
function pop(title,content){
 modal.innerHTML=`<div class="line"><h2>${title}</h2>${action('close','Close','ghost')}</div>${content}<output class="error"></output>`
 modal.showModal()
}
const skills=['Landing page','Logo design','Launch video','SEO','Photography','Podcast editing','Copywriting','Python development','Music production','Illustration','Hindi translation','English lessons','Social media marketing','UI/UX design']
function edit(counter, draft={}){
 const me=s.people[0]
 const box=(key,label)=>field(key,label,draft[key]??(s.status==='idle'?'':me[key]),'text','list="skills" maxlength="56" autocomplete="off"')
 const number=(key,label,value)=>field(key,label,value,'number','min="1" max="168"')
 const form=counter?'<p>Everyone will need to approve the new terms.</p>':`
 <datalist id="skills">${skills.map(x=>'<option value="'+x+'">').join('')}</datalist>
 <p>Choose a suggestion or type your own skill. Use a short name in any language.</p>
 <div class="pair">${box('offer','I can offer')}${box('need','I need')}</div>
 <label>What should the other person deliver?<input name="brief" maxlength="220" placeholder="For example, edit one 15-minute podcast" value="${esc(draft.offer?'':s.brief)}"></label>
 <div class="pair">${number('hours','Hours I can give',draft.hours??s.hours)}${field('deadline','Due by (UTC)',draft.deadline??s.deadline,'date')}</div>
 <div class="pair">${number('target','Hours I want',draft.target??(s.status==='idle'?3:s.target))}${number('floor','Minimum I’ll accept',draft.floor??s.floor)}</div>
 <small>Your agent asks for the target and can go as low as your minimum. You approve the final deal.</small>`
 pop(counter?'Change video length':'Set up your agent',`<form id="terms">${form}<div id="duration">${field('seconds',counter?'New duration in seconds':'Video target or editing limit (seconds)',counter?s.seconds:draft.seconds??s.preferred,'number','min="1" max="60"')}${counter?'':field('minimum','Minimum acceptable seconds',Math.min(s.minimum,draft.seconds??60),'number','min="1" max="60"')}</div>${counter?'':`<label class="consent"><input name="visible" type="checkbox" ${s.visible&&s.status==='searching'&&!draft.offer?'checked':''}>Show my name, skills, request, deadline and reputation to signed-in members while I search.</label><small>Matches see your request either way. Keep personal details out of the brief.</small>`}<button class="primary">${counter?'Propose new terms':'Find my exchange'}</button></form>`)
 const f=$('#terms')
 if(!counter){
  f.oninput=f.onchange=()=>$('#duration').hidden=![f.offer.value,f.need.value].some(v=>/^(launch video|video|video editing|video editor|वीडियो एडिटिंग)$/i.test(v.trim()))
  f.onchange()
 }
 f.onsubmit=e=>{
  e.preventDefault()
  const data=Object.fromEntries([...new FormData(f)].map(([k,v])=>[k,['hours','target','floor','seconds','minimum'].includes(k)?Number(v):v]))
  data.visible=!!f.visible?.checked
  if(!counter && $('#duration').hidden){data.seconds=60;data.minimum=30}
  commit(counter?'counter':'search',data)
 }
}
function reputation(p){
 return `${Number(p.completed)||0} completed${p.votes?' · ★ '+p.stars+' ('+p.votes+')':''}`
}
function market(){
 const cards=s.market||[]
 return `<section class="market"><div class="line"><h2>Open requests</h2><span class="pill">${cards.length} shared</span></div>
 <p>Signed-in members choose which requests to share. Your agent also checks private matches.</p>
 ${cards.length?`<input id="filter" aria-label="Filter requests" placeholder="Search by skill"><div class="cards">${cards.map((p,i)=>`<article class="box"><small>${esc(p.name)} · ${reputation(p)}</small><b>${esc(p.offer)}</b>Needs ${esc(p.need)}<p>${esc(p.brief)}</p><small>Due ${esc(p.deadline)}</small>${['idle','searching','completed'].includes(s.status)?action('reply-'+i,'Draft a swap'):''}</article>`).join('')}</div>`:'<div class="box">No shared requests yet. Start a search and your agent will keep checking while you’re away.</div>'}</section>`
}
async function commit(a,data={},file){
 if(busy)return
 busy=true
 const submit=modal.querySelector('form button.primary')
 if(submit){submit.disabled=true;submit.textContent='Checking terms…'}
 try{
 const body={action:a,revision:s.revision,room:s.room,...data}
 const endpoint=file?'upload?'+new URLSearchParams({...body,file:file.name,stage:a}):'trade'
 s=await api(endpoint,body,file);modal.close();render()
 }catch(e){error(e)}finally{busy=false;if(submit){submit.disabled=false;submit.textContent='Try again'}}
}
function upload(stage){
 return `<form id="upload" data-stage="${stage}"><label>Upload your ${stage} · 3 MB max<input type="file" required accept=".png,.jpg,.jpeg,.pdf,.zip,.webm,.mp4,.txt"></label><button class="primary">Submit ${stage}</button></form>`
}
function handoff(me,prev){
 const link=stage=>`<a class="download" href="/api/download?room=${encodeURIComponent(s.room)}&stage=${stage}">Download ${esc(prev.name)}’s ${stage}</a>`
 const n=s.people.length
 if(s.reviewed.length<n){
 return `<h2>Review previews</h2><p>${s.reviewed.length} of ${n} approved</p>${!s.previews.includes(me.id)?`<div class="error">${esc(s.corrections[me.id])}</div>`+upload('preview'):'Your preview is submitted.'}${s.previews.includes(prev.id)?link('preview')+(s.reviewed.includes(prev.id)?'Preview approved':`<div class="row">${action('review','Approve preview','primary')}${action('reject','Request change')}</div>`):'Waiting for the incoming preview.'}`
 }
 if(s.delivered.length<n)return `<h2>Final files</h2><p>${s.delivered.length} of ${n} submitted. Downloads unlock after everyone uploads.</p>${s.delivered.includes(me.id)?'Your file is ready.':upload('final')}`
 return `<h2>${s.status==='completed'?'Exchange completed':'Confirm receipt'}</h2>${link('final')}${s.accepted.includes(prev.id)?'Receipt confirmed':'<label>Rate this delivery (optional)<select id="rating"><option value="">Skip rating</option>'+[5,4,3,2,1].map(n=>'<option value="'+n+'">'+n+' / 5</option>').join('')+'</select></label>'+action('accept','Accept delivery','primary')}<p>Save your file before starting another exchange.</p>`
}
function render(){
 const ps=s.people,me=ps[0],prev=ps.at(-1),pro=s.status==='proposed',open=['idle','searching','completed'].includes(s.status)
 const label=v=>v==='Launch video'?Number(s.seconds)+'s launch video':esc(v)
 $('#tabs').innerHTML='<a href="/deals.html" class="mint">Projects</a>'+action('coach','My agent')+action('refresh','Refresh')+action('logout','Sign out')
 const next=open?action('new',s.status==='searching'?'Edit request':'New request','primary'):!s.paused?action('withdraw','Withdraw'):''
 const terms=`<div class="box"><small class="purple">You give</small><b>${label(me.offer)}</b>To ${esc(ps[1]?.name)} ${s.effort?s.effort[0]+'h':''}<p>${esc(ps[1]?.brief)}</p></div><div class="box"><small class="mint">You receive</small><b>${label(me.need)}</b>From ${esc(prev.name)} ${s.effort?s.effort.at(-1)+'h':''}<p>${esc(me.brief)}</p></div><p>Due ${esc(s.deadline)} UTC · One revision</p>`
 const controls=pro?`<h2>Review proposal</h2>${s.effort?action('adjust','Counter hours'):''}<small>Expires ${new Date(s.expires*1000).toLocaleString()}</small>${ps.map(p=>`<div class="line">${esc(p.name)}<span class="mint">${s.approved.includes(p.id)?'Approved':'Pending'}</span></div>`).join('')}${s.approved.includes(me.id)?'':action('approve','Approve my part','primary')}${ps.some(p=>p.offer==='Launch video')?action('counter','Counteroffer'):''}`:''
 root.innerHTML=`<div class="line"><div><h1>Hi, ${esc(me.name)}</h1><p>Personal agent · ${reputation(me)}</p></div>${next}</div><div class="member"><section class="map"><div class="line bar"><h2>${ps.length>2?ps.length+'-person exchange':ps.length===2?'Direct swap':'Your network'}</h2><span class="pill">${s.paused?'Paused':s.status}</span></div><div id="graph"></div>${ps.length>1?'<div class="routes">'+ps.map((p,i)=>`<div><strong>${esc(p.name)} → ${esc(ps[(i+1)%ps.length].name)}</strong>${label(p.offer)} ${s.effort?' · '+s.effort[i]+'h':''}<small>${esc(ps[(i+1)%ps.length].brief)}</small></div>`).join('')+'</div>':''}</section><aside><section class="side">${ps.length===1?`<h2>${s.status==='idle'?'What can you trade?':'Searching for a match'}</h2><p>${s.status==='idle'?'Create a request to match with other accounts on this server.':esc(me.offer)+' for '+esc(me.need)+'. Your agent checks new listings automatically.'}</p>${action('new',s.status==='idle'?'Set up my request':'Update preferences','primary')}<a href="/workspace.html">Explore the sample exchange</a>${action('import','Import agent draft')}${s.status==='searching'?action('stop','Stop search','ghost'):''}`:terms+(s.paused?'<p>Paused for review. No further submissions are allowed.</p>':pro?controls:handoff(me,prev))}</section></aside></div><section><h2 class="bar">Agent activity</h2>${s.events.slice().reverse().map(e=>`<div class="log">${esc(e)}</div>`).join('')}</section>${market()}`
 if(pro && !s.paused && s.effort?.length===ps.length && ps.length>1){
  const panel=hourCheck(ps,s.effort)
  if(s.effort[0]!==s.effort.at(-1)){
   const tip=document.createElement('p')
   const give=s.effort[0], get=s.effort.at(-1)
   tip.textContent=give>get?'Try offering '+get+'h if the recipient’s minimum allows it.':
    give>=s.floor?'You can request '+give+'h instead.':'Matching your offer would put you below your minimum of '+s.floor+'h.'
   panel.append(tip)
  }
  $('[data-a="adjust"]').before(panel)
 }
 if($('#filter'))$('#filter').oninput=e=>document.querySelectorAll('.cards article').forEach(c=>c.hidden=!c.textContent.toLowerCase().includes(e.target.value.toLowerCase()))
 $('#graph').append(network(ps.map((p,i)=>({...p,isMe:i===0})),s.seconds,p=>pop(esc(p.name),`<p>Offers ${label(p.offer)}<br>Needs ${label(p.need)}<br>${reputation(p)}</p>`)))
 if($('#upload'))$('#upload').onsubmit=e=>{e.preventDefault();const file=$('input[type=file]').files[0]
 if(!file||file.size>3*1024*1024)return error(Error('Choose a file up to 3 MB.'))
 commit(e.target.dataset.stage,{},file)}
}
document.onclick=async e=>{
 const a=e.target.closest('[data-a]')?.dataset.a
 if(!a)return
 if(a==='close')return modal.close()
 if(a==='refresh')return refresh(true)
 if(a==='logout'){
  try{await api('auth',{action:'logout'});location.hash='signin'}catch(e){error(e)}
  return
 }
 if(a==='adjust'){
  pop('Counter hours','<label>Which side?<select id="which"><option value="give">My work</option><option value="get">Work I receive</option></select></label>'+field('amount','Proposed hours',s.effort[0],'number','min="1" max="168"')+'<p>Everyone will need to approve the new terms.</p>'+action('adjustSend','Send counteroffer','primary'))
  $('#which').onchange=()=> $('[name=amount]').value=s.effort[$('#which').value==='get'?s.effort.length-1:0]
  return
 }
 if(a==='adjustSend')return commit('adjust',{incoming:$('#which').value==='get',amount:Number($('[name=amount]').value)})
 if(a==='accept')return commit('accept',{rating:Number($('#rating').value)||null})
 if(a.startsWith('reply-')){
  const p=s.market[Number(a.slice(6))]
  return edit(false,{offer:p.need,need:p.offer,deadline:p.deadline})
 }
 if(a==='stop')return commit('withdraw')
 if(a==='import'){
 pop('Import agent draft','<p>Paste the LP1 code from a Loopact agent response. Review the request before you start searching.</p>'+field('draft','Draft code')+action('decode','Review request','primary'))
 return
 }
 if(a==='decode'){
 const code=$('[name=draft]').value.trim().toUpperCase().match(/^LP1-([PLV])([PLV])-(\d{1,3})-(\d{1,2})$/)
 if(!code||code[1]===code[2]||+code[3]<1||+code[3]>168||+code[4]<1||+code[4]>60)return error(Error('Check the LP1 code.'))
 const labels={P:'Landing page',L:'Logo design',V:'Launch video'}
 modal.close();edit(false)
 const f=$('#terms')
 f.offer.value=labels[code[1]];f.need.value=labels[code[2]];f.hours.value=code[3];f.seconds.value=code[4];f.minimum.value=Math.min(30,+code[4]);f.onchange()
 return
 }
 if(a==='coach'){
  const idle=['idle','searching','completed'].includes(s.status)
  const me=s.people[0]
  const listed=(s.market||[]).filter(p=>p.offer.toLowerCase()===me.need.toLowerCase())
  const info=s.status==='searching'?
    `Your agent can offer up to ${s.hours}h of ${esc(me.offer)}. It asks for ${s.target}h of ${esc(me.need)} and can accept ${s.floor}h or more. ${listed.length} shared requests offer that skill. The full exchange still needs to meet everyone’s limits.`:
    s.status==='proposed'?`Your agent found a trade with ${s.people.length} people. ${s.effort?'You give '+s.effort[0]+'h and receive '+s.effort.at(-1)+'h.':''} Review the work and the deadline before you approve.`:
    s.status==='active'?'Review each preview before you upload final files.':'What would you like to trade next?'
  pop('My agent',`<p>${info}</p>${idle?'<form id="assist"><label>Describe a new trade<input required maxlength="350" placeholder="Photography → SEO"></label><button class="primary">Review draft</button></form>':''}`)
  if(idle)$('#assist').onsubmit=async event=>{
   event.preventDefault()
   try{
    const request=await api('preview',{text:$('#assist input').value})
    if($('#assist')&&modal.open){modal.close();edit(false,request)}
   }catch(err){error(err)}
  }
  return
 }
 if(a==='new'||a==='counter')return edit(a==='counter')
 if(a==='withdraw')return pop('Leave this exchange?',`<p>${s.status==='active'?'This pauses everyone’s work.':'The other participants will need another match.'}</p><br>${action('leave','Confirm withdrawal')}`)
 if(a==='reject'){
 pop('Request a change',field('reason','What needs fixing?')+action('reason','Send feedback'))
 return
 }
 if(a==='reason')return commit('reject',{reason:$('dialog input').value})
 commit(a==='leave'?'withdraw':a)
}
let refreshing=false
async function refresh(manual=false){
 if(refreshing||busy||modal.open||document.hidden||(!manual&&$('#filter')?.value))return
 if($('#upload input')?.files.length){
  if(manual)error(Error('Submit or clear your selected file first.'))
  return
 }
 const current=s
 const refreshButton=$('[data-a="refresh"]')
 if(refreshButton&&manual)refreshButton.textContent='Refreshing…'
 refreshing=true
 try{
  const incoming=await api('me')
  if(!busy&&!modal.open&&s===current&&!$('#upload input')?.files.length&&JSON.stringify(incoming)!==JSON.stringify(s)){
   s=incoming
   render()
   const draft=sessionStorage.getItem('loopactDraft')
   if(draft){
    sessionStorage.removeItem('loopactDraft')
    if(['idle','searching','completed'].includes(s.status))edit(false,JSON.parse(draft))
   }
  }
 }catch(e){
  if(!s)root.innerHTML='<p>Unable to open your workspace.</p>'+action('refresh','Retry')
  error(e)
 }finally{
  refreshing=false
  if(refreshButton&&manual){
   refreshButton.textContent='Refresh'
  }
 }
}
if(location.hash.startsWith('#draft?')){
 const q=new URLSearchParams(location.hash.split('?')[1])
 const draft={}
 for(const k of ['offer','need','seconds','hours','target','floor'])if(q.has(k))draft[k]=q.get(k).slice(0,56)
 sessionStorage.setItem('loopactDraft',JSON.stringify(draft))
 history.replaceState(null,'','#home')
}
if(location.hash==='#home'){
 refresh()
 setInterval(()=>refresh(),15000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})
}else login()
