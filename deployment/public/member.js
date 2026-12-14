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
function edit(counter){
 const select=(key,label)=>`<label>${label}<select name="${key}">${['Landing page','Logo design','Launch video'].map(v=>`<option ${v===s.people[0][key]?'selected':''}>${v}</option>`).join('')}</select></label>`
 pop(counter?'Change video length':'Your skill exchange',`<form id="terms">${counter?'<p>Everyone will need to approve the new terms.</p>':select('offer','I can offer')+select('need','I need')+field('hours','Hours available',s.hours,'number','min="1" max="168"')+field('deadline','Deliver by (UTC)',s.deadline,'date')}<div id="duration">${field('seconds',counter?'New duration in seconds':'Video seconds · target if receiving, limit if editing',counter===true?s.seconds:counter||s.preferred,'number','min="1" max="60"')}${counter?'':field('minimum','Minimum acceptable seconds',s.minimum,'number','min="1" max="60"')}</div><p>Matches can see your display name and the agreed tasks. One revision per preview.</p><br><button class="primary">${counter?'Propose new terms':'Find my exchange'}</button></form>`)
 const f=$('#terms')
 if(!counter){f.onchange=()=>$('#duration').hidden=![f.offer.value,f.need.value].includes('Launch video');f.onchange()}
 f.onsubmit=e=>{e.preventDefault();commit(counter?'counter':'search',Object.fromEntries([...new FormData(f)].map(([k,v])=>[k,['hours','seconds','minimum'].includes(k)?Number(v):v])))}
}
async function commit(a,data={},file){
 if(busy)return
 busy=true
 try{
 const body={action:a,revision:s.revision,room:s.room,...data}
 const endpoint=file?'upload?'+new URLSearchParams({...body,file:file.name,stage:a}):'trade'
 s=await api(endpoint,body,file);modal.close();render()
 }catch(e){error(e)}finally{busy=false}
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
 return `<h2>${s.status==='completed'?'Exchange completed':'Confirm receipt'}</h2>${link('final')}${s.accepted.includes(prev.id)?'Receipt confirmed':action('accept','Accept delivery','primary')}<p>Save your file before starting another exchange.</p>`
}
function render(){
 const ps=s.people,me=ps[0],prev=ps.at(-1),pro=s.status==='proposed',open=['idle','searching','completed'].includes(s.status)
 const label=v=>v==='Launch video'?Number(s.seconds)+'s launch video':esc(v)
 $('#tabs').innerHTML=action('refresh','Refresh')+action('logout','Sign out')
 const next=open?action('new',s.status==='searching'?'Edit request':'New request','primary'):!s.paused?action('withdraw','Withdraw'):''
 const terms=`<div class="box"><small class="purple">You give</small><b>${label(me.offer)}</b>To ${esc(ps[1]?.name)}</div><div class="box"><small class="mint">You receive</small><b>${label(me.need)}</b>From ${esc(prev.name)}</div><p>Due ${esc(s.deadline)} UTC · One revision</p>`
 const controls=pro?`<h2>Approve proposal</h2><small>Expires ${new Date(s.expires*1000).toLocaleString()}</small>${ps.map(p=>`<div class="line">${esc(p.name)}<span class="mint">${s.approved.includes(p.id)?'Approved':'Pending'}</span></div>`).join('')}${s.approved.includes(me.id)?'':action('approve','Approve my part','primary')}${ps.some(p=>p.offer==='Launch video')?action('counter','Counteroffer'):''}`:''
 root.innerHTML=`<div class="line"><div><h1>Hi, ${esc(me.name)}</h1><p>Personal workspace</p></div>${next}</div><div class="member"><section class="map"><div class="line bar"><h2>${ps.length===3?'Three-way loop':ps.length===2?'Direct swap':'Your network'}</h2><span class="pill">${s.paused?'Paused':s.status}</span></div><div id="graph"></div></section><aside><section class="side">${ps.length===1?`<h2>${s.status==='idle'?'What can you trade?':'Searching for a match'}</h2><p>${s.status==='idle'?'Create a request to match with other accounts on this server.':esc(me.offer)+' for '+esc(me.need)+'. Your agent checks new listings automatically.'}</p>${action('new',s.status==='idle'?'Set up my request':'Update preferences','primary')}<a href="/workspace.html">Explore the sample exchange</a>${action('import','Import agent draft')}${s.status==='searching'?action('stop','Stop search','ghost'):''}`:terms+(s.paused?'<p>Paused for review. No further submissions are allowed.</p>':pro?controls:handoff(me,prev))}</section></aside></div><section><h2 class="bar">Exchange activity</h2>${s.events.slice().reverse().map(e=>`<div class="log">${esc(e)}</div>`).join('')}</section>`
 $('#graph').append(network(ps.map((p,i)=>({...p,isMe:i===0})),s.seconds,p=>pop(esc(p.name),`<p>Offers ${label(p.offer)}<br>Needs ${label(p.need)}</p>`)))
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
 if(refreshing||busy||modal.open||document.hidden)return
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
if(location.hash==='#home'){
 refresh()
 setInterval(()=>refresh(),15000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})
}else login()
