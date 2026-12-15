import {ready,suggest,review} from './assistant.js'
let hasAI=false
const $=id=>document.getElementById(id), form=$('project'), modal=document.querySelector('dialog')
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
const money=n=>'₹'+Number(n).toLocaleString('en-IN')
const colors=['#6eeab8','#b797ff','#ffbf70','#73caff','#fe93c6']
const fmt=v=>['zip','png','txt','jpg','pdf','mp4','mp3'].map(x=>`<option value="${x}" ${x===v?'selected':''}>${x.toUpperCase()}</option>`).join('')
const today=n=>new Date(Date.now()+86400000*n).toISOString().slice(0,10)
const btn=(a,title,primary=false)=>`<button type="button" data-act="${a}" class="${primary?'primary':''}">${title}</button>`
let state,tab='plan',timer,items=[],busy=false,editing=null
function notice(msg){
 clearTimeout(timer)
 $('notice').textContent=msg
 timer=setTimeout(()=>$('notice').textContent='',6000)
}
async function request(data,file,path='deals'){
 let url='/api/'+path
 if(file)url+='?'+new URLSearchParams(data)
 const r=await fetch(url,data?{method:'POST',body:file||JSON.stringify(data),headers:{'Content-Type':file?'application/octet-stream':'application/json'}}:{})
 if(r.status===401)return null
 const j=await r.json().catch(()=>({error:'Please retry in a moment.'}))
 if(!r.ok)throw Error(j.error||'Request failed.')
 return j
}
function read(f){
 const d=Object.fromEntries(new FormData(f))
 for(const input of f.querySelectorAll('input[type=number][name]'))d[input.name]=Number(input.value)
 return d
}
function collect(){
 const d=read(form)
 d.tasks=[...$('tasks').children].map(el=>{
  const row={}
  for(const x of el.querySelectorAll('[data-k]'))row[x.dataset.k]=x.type==='number'?Number(x.value):x.value
  if(!['txt','zip'].includes(row.fmt))row.check=''
  return row
 })
 return d
}
let changes=0, builtBrief=$('brief').value
function briefState(){
 const stale=$('brief').value!==builtBrief
 $('stale').hidden=!stale
 for(const k of ['save','cash','time'])$(k).disabled=stale
 if(stale)$('basket').replaceChildren()
}
$('brief').oninput=()=>{changes++;briefState()}
$('undoBrief').onclick=()=>{changes++;$('brief').value=builtBrief;briefState()}

function estimate(){
 changes++
 $('basket').replaceChildren()
 const d=collect()
 const sum=d.tasks.reduce((a,t)=>a+t.effort,0), total=sum*d.rate
 const gap=total-d.cash-d.hours*d.rate
 $('summary').innerHTML=[['Tasks',d.tasks.length],['Estimated work',sum+'h'],['Estimated value',money(total)],['Cash limit',money(d.cash)],['Available to trade',d.hours+'h']].map(([key,val])=>`<div><small>${key}</small><b>${val}</b></div>`).join('')
 form.elements.offer.required=d.hours>0
 for(const [i,el] of [...$('tasks').children].entries()){
  el.querySelector('small').textContent='TASK '+String(i+1).padStart(2,'0')
  el.style.setProperty('--accent',colors[i%colors.length])
  el.querySelector('b').textContent=money(d.rate*d.tasks[i].effort)
  const check=el.querySelector('[data-k=check]')
  check.parentElement.hidden=!['txt','zip'].includes(d.tasks[i].fmt)
  check.placeholder=d.tasks[i].fmt==='zip'?'Required file, e.g. index.html':'Required phrase, e.g. target audience'
 }
 $('estimate').innerHTML=`<div class="line">Estimated value <b>${money(total)}</b></div><div class="meter">${d.tasks.map((t,i)=>`<i style="flex:${Math.max(0,t.effort)};background:${colors[i%colors.length]}"></i>`).join('')}</div>
 <div>${sum}h of work · ${money(d.cash)} cash + ${d.hours}h available</div>
 <p class="mint">${gap>0?money(gap)+' over budget at this rate.':'If each hour trades equally, you need '+money(Math.max(0,total-d.hours*d.rate))+' in cash.'}</p>`
 $('add').disabled=d.tasks.length>=8
}
function add(t={}){
 const el=document.createElement('section');el.className='task'
 el.innerHTML=`<div class="rowtop"><small></small><b></b><button type="button" class="ghost">Remove</button></div>
 <label>Skill<input data-k="skill" maxlength="56" required value="${esc(t.skill)}"></label>
 <label>What should they deliver?<input data-k="brief" value="${esc(t.brief)}" required maxlength="220"></label>
 <div class="pair"><label>Estimated hours<input type="number" data-k="effort" min="1" max="168" required value="${esc(t.effort??3)}"></label><label>File type<select data-k="fmt">${fmt(t.fmt??'txt')}</select></label></div>
 <label>Optional file check<input data-k="check" maxlength="80" value="${esc(t.check)}"></label>`
 el.querySelector('button').onclick=()=>{el.remove();estimate()}
 $('tasks').append(el);estimate()
}
function populate(d){
 builtBrief=$('brief').value;briefState()
 for(const k of ['cash','hours','rate','offer','title','deadline'])if(d[k]!=null)form.elements[k].value=d[k]
 $('tasks').replaceChildren()
 d.tasks.forEach(add)
 if(!d.tasks.length)add()
 estimate()
}
for(const prefer of ['cash','time'])$(prefer).onclick=async()=>{
 if(!form.reportValidity())return
 const id=++changes
 $('basket').textContent='Comparing sample offers…'
 try{
  const b=await request({simulate:{...collect(),prefer}},null,'preview')
  if(id!==changes)return
  $('basket').innerHTML=b.fits?`<div class="quote"><div class="rowtop"><b class="mint">${cost(b)}</b><small>Selected from ${b.options} combinations within your limits</small></div>${b.rows.map(r=>`<div class="rowtop"><span>${esc(r.skill)} · ${r.name} · ${r.days} days</span><b>${cost(r)}</b></div>`).join('')}<p>Sample providers value your time at the planning rate. Save your plan to check real offers.</p></div>`:'No sample combination covers every task. Try adjusting your limits or deadline.'
 }catch(e){$('basket').textContent=e.message}
}
$('add').onclick=()=>add()
form.oninput=estimate
form.elements.deadline.min=today(0)
$('split').onclick=async()=>{
 const key=++changes,text=$('brief').value
 $('split').disabled=true
 $('split').textContent='Building…'
 try{
  const d=await request({projectBrief:text},null,'preview')
  if(key!==changes||text!==$('brief').value)return notice('Your inputs changed. Rebuild when ready.')
  populate(d)
  $('explain').textContent=d.tasks.length?'Review the suggested tasks and your offer. Edit anything the planner missed.':'No familiar skill found. Type your own task below.'
 }catch(e){notice(e.message)}
 finally{$('split').disabled=false;$('split').textContent='Build my plan ↗'}
}
function sign(){
 try{sessionStorage.setItem('dealDraft',JSON.stringify({plan:collect(),text:$('brief').value,builtBrief,tab}))}catch{return notice('Enable tab storage to keep this draft while you sign in.')}
 location.href='/workspace.html#manager'
}
$('wallet').onclick=e=>{if(!state){e.preventDefault();sign()}}
function show(key){
 tab=key
 for(const k of ['plan','jobs','offers'])$(k).hidden=k!==key
 document.querySelectorAll('[data-tab]').forEach(el=>el.classList.toggle('selected',el.dataset.tab===key))
}
document.querySelectorAll('[data-tab]').forEach(el=>el.onclick=()=>{show(el.dataset.tab);if(tab!=='plan')refresh()})
function pop(title,contents,submit,fn){
 modal.innerHTML=`<div class="line"><h2>${title}</h2><button class="ghost" id="dismiss">Close</button></div><form>${contents}<button class="primary">${submit}</button><output class="error"></output></form>`
 $('dismiss').onclick=()=>modal.close()
 const f=modal.querySelector('form')
 f.onsubmit=e=>{e.preventDefault();fn(read(f))}
 modal.showModal()
}
async function commit(data,key,file){
 if(busy)return
 if(!state)return sign()
 busy=true
 const trigger=document.activeElement
 if(trigger?.tagName==='BUTTON')trigger.disabled=true
 notice(data.action==='invite'?'The two agents are checking the quote…':'Saving…')
 try{
  const result=await request(data,file)
  if(!result)return sign()
  state=result
  if(data.action==="profile")applyPrefs()
  modal.close()
  dashboard();show(key);notice('Saved.')
  if(['create','edit'].includes(data.action)){editing=null;$('save').textContent='Save and find providers';$('newplan').hidden=true;sessionStorage.removeItem('dealDraft');scrollTo(0,0)}
 }catch(e){
  if(modal.open){modal.querySelector('output').textContent=e.message;notice('')}
  else notice(e.message)
 }finally{busy=false;if(trigger?.tagName==='BUTTON')trigger.disabled=false}
}
form.onsubmit=e=>{
 e.preventDefault()
 const d=collect()
 if($('brief').value!==builtBrief)return notice('Rebuild or restore your brief first.')
 if(!d.tasks.length)return notice('Add at least one task.')
 commit(editing?{action:'edit',...editing,...d}:{action:'create',...d},'jobs')
}
$('sell').onclick=()=>{
 if(!state){show('offers');return sign()}
 pop('Offer a service',`<small>Your offer can appear in matching projects. Your hourly credit determines how much of the price a client can work off. You review each proposal.</small>
 <label>Skill<input name="skill" required maxlength="56" placeholder="Logo design"></label>
 <label>What’s included?<input name="scope" required maxlength="220" placeholder="One logo and one revision"></label>
 <div class="pair"><label>Price (₹)<input type="number" name="fee" min="1" value="3000" required></label><label>Delivery days<input type="number" name="days" min="1" value="5" required></label></div>
 <label>Skill accepted in return<input name="need" placeholder="Python development" maxlength="56"></label>
 <div class="pair"><label>Trade hours accepted<input type="number" name="cap" value="0" min="0" max="168" required></label><label>Credit per hour (₹)<input name="credit" type="number" value="500" min="0" required></label></div>
 <label>File I want in return<select name="fmt">${fmt('zip')}</select></label>`,'List my service',d=>commit({action:'list',...d},'offers'))
}
const cost=q=>money(q.cash)+' + '+q.hours+'h'
function job(t){
 const index=items.push(t)-1
 const base={project:t.project,task:t.id,rev:t.rev}
 const mine=t.client?'client':'provider',other=t.client?'provider':'client'
 let body=''
 if(t.status==='open'){
  body=t.quotes.map((q,i)=>`<div class="quote"><div class="rowtop"><b>${esc(q.alias)} · ${q.days} days</b><b class="mint">${cost(q)}</b></div><p>${esc(q.scope)}</p><p>${esc(q.bio)} ${q.portfolio?'<a class="mint" rel="noopener noreferrer" target="_blank" href="'+esc(q.portfolio)+'">Portfolio ↗</a>':''}</p><p>List price ${money(q.fee)}${q.hours?' · You deliver '+esc(t.offer)+' ('+q.fmt.toUpperCase()+')':''}</p><div class="actions">${btn('invite-'+i,'Review proposal',true)}</div></div>`).join('')||'<p>No provider fits the skill, remaining budget and delivery date yet. Refresh to check again.</p>'
 }else{
  body=`<p>${esc(t.alias)} · ${esc(t.scope)}</p><h3 class="mint">${cost(t)} ${t.hours?' · '+esc(t.offer)+' in '+t.returnFmt.toUpperCase():''}</h3>`
  if(t.status==='pending')body+='<div class="actions">'+(t.turn===mine?btn('approve','Approve terms',true)+btn('counter','Counteroffer'):'Waiting for the other person.')+btn('cancel','Withdraw')+'</div>'
  if(t.status==='active'||t.status==='complete'){
   const own=t.files[mine],incoming=t.files[other]
   if(own)body+='<p>Your file · '+(own.accepted?'Accepted':'Awaiting review')+'</p>'
   else if(!t.client||t.hours)body+=`<p>${esc(t[mine+'Fix'])}</p><label>Submit ${t.client?t.returnFmt:t.fmt} · 3 MB max<input type="file"></label><div class="actions">${btn('deliver','Check and send')}</div>`
   if(incoming)body+=`<div class="quote">${hasAI&&t.client&&incoming.fmt==='txt'?btn('reviewText','Review text on this device'):''}${esc(incoming.facts.join(' · '))}<p>SHA-256 · ${esc(incoming.sha256)}</p><p>Review the content yourself. Files are not scanned for malware.</p><div class="actions"><a href="/api/deals?${new URLSearchParams({...base,action:'download'})}">Download file</a>${incoming.accepted?'Accepted':btn('accept','Accept work',true)+btn('fix','Ask for changes')}</div></div>`
  }
 }
 return `<div class="job" data-i="${index}"><div class="rowtop"><h3>${esc(t.skill)}</h3><span class="pill">${t.status}</span></div><p>${esc(t.brief)} · ${t.fmt.toUpperCase()} ${t.check?' · Required: '+esc(t.check):''}</p><p>${t.deadline<today(0)&&t.status!=='complete'?'Overdue':'Due'} ${t.deadline} UTC</p>${body}</div>`
}
function dashboard(){
 items=[]
 if(!state){
  $('alerts').hidden=true
  $('jobs').innerHTML=$('offers').innerHTML='<section>Sign in to save projects, offer services and review proposals.<div class="actions">'+btn('sign','Sign in with ASI Wallet',true)+'</div></section>'
  return
 }
 $('alerts').hidden=!('Notification' in window)
 $('wallet').href='/workspace.html#home';$('wallet').textContent=state.name+' · Workspace ↗'
 $('save').textContent=editing?'Update project':'Save and find providers'
 const refresh='<div class="actions">'+btn('refresh','Refresh offers')+'<small>Proposals reserve your budget. Cash is settled outside Loopact.</small></div>'
 $('jobs').innerHTML=refresh+(state.projects.slice().reverse().map(p=>`<section><div class="rowtop"><h2>${esc(p.title)}</h2><span class="mint">${money(p.leftCash)} + ${p.leftHours}h left</span></div><p>${p.tasks.filter(t=>t.status==='complete').length} of ${p.tasks.length} done · ${p.deadline} · ${esc(p.offer||'Cash only')}</p>${p.tasks.map(job).join('')}${p.tasks.every(t=>t.status==='open')?'<div class="actions">'+btn('edit-'+p.id,'Edit plan')+btn('remove-'+p.id,'Remove project')+'</div>':''}</section>`).join('')||'<section>No projects yet. Save a plan to start matching.</section>')
 $('offers').innerHTML=refresh+'<section><h2>My services</h2>'+state.services.map(s=>`<div class="quote"><b>${esc(s.skill)} · ${money(s.fee)}</b><p>${esc(s.scope)} · ${s.days} days</p><p>${s.cap?'Accept up to '+s.cap+'h of '+esc(s.need)+' at '+money(s.credit)+'/h':'Cash only'}</p>${btn('remove-'+s.id,'Unlist')}</div>`).join('')+'<div class="actions">'+btn('sell','Offer a service')+'</div></section><section><h2>Incoming proposals</h2>'+(state.inbox.map(job).join('')||'<p>No proposals yet.</p>')+'</section>'
}
document.addEventListener('click',e=>{
 const a=e.target.dataset.act
 if(!a)return
 if(a==='sign')return sign()
 if(a==='refresh')return refresh()
 if(a==='sell')return $('sell').click()
 if(a.startsWith('edit-')){
  const p=state.projects.find(p=>p.id===a.slice(5))
  editing={id:p.id,rev:p.rev}
  $('save').textContent='Update project'
  $('brief').value=p.tasks.map(t=>t.skill).join(', ')
  $('newplan').hidden=false
  populate(p);show('plan');scrollTo(0,0);return
 }
 if(a.startsWith('remove-'))return pop('Remove this entry?','<p>It will no longer appear in searches.</p>','Remove',()=>commit({action:'remove',id:a.slice(7)},tab))
 const card=e.target.closest('.job'),t=items[Number(card.dataset.i)]
 const base={project:t.project,task:t.id,rev:t.rev,action:a}
 if(a.startsWith('invite-')){
  const q=t.quotes[Number(a.slice(7))]
  return pop('Send this proposal?',`<p>Share the task and deadline with ${esc(q.alias)}. Reserve ${cost(q)} until they respond. No money moves here.</p>`,'Send proposal',()=>commit({...base,action:'invite',service:q.service,cash:q.cash,hours:q.hours},tab))
 }
 if(a==='counter')return pop('Counteroffer',`<label>Cash (₹)<input name="cash" type="number" min="0" value="${t.cash}" required></label><label>Trade hours<input name="hours" type="number" min="0" max="${t.cap}" value="${t.hours}" required></label>`,'Propose terms',d=>commit({...base,...d},tab))
 if(a==='fix')return pop('Request a revision','<label>What needs changing?<input required maxlength="220" name="reason"></label>','Send feedback',d=>commit({...base,...d},tab))
 if(a==='reviewText'){
  const output=document.createElement('p')
  e.target.after(output)
  e.target.disabled=true
  output.textContent='Comparing the first 5,500 characters with your brief…'
  fetch('/api/deals?'+new URLSearchParams({...base,action:'download'})).then(async r=>{
   if(!r.ok)throw Error('No file')
   output.textContent='AI suggestion · '+await review(t.brief,await r.text())
  }).catch(()=>{output.textContent='Review unavailable. Check the file manually.'}).finally(()=>{e.target.disabled=false})
  return
 }
 if(a==='deliver'){
  const file=card.querySelector('input').files[0]
  if(!file||file.size>3*1024**2)return notice('Choose a file up to 3 MB.')
  return commit(base,tab,file)
 }
 if(a==='approve'||a==='accept'||a==='cancel')return pop(e.target.textContent+'?',`<p>${esc(t.skill)} · ${cost(t)}. ${a==='approve'?'You agree to the work and deadline. Cash is settled separately.':a==='cancel'?'The reserved budget will return to the project.':'This confirms that you reviewed the file.'}</p>`,'Confirm',()=>commit(base,tab))
})
let alerted=false,firstLoad=true
function applyPrefs(){
 const pref=state?.profile
 if(!pref?.rate)return
 form.elements.rate.value=pref.rate
 if(pref.skill)form.elements.offer.value=pref.skill
 estimate()
}
$('profile').onclick=()=>{
 if(!state)return sign()
 const pr=state.profile||{}
 pop('My preferences',`<small>Save your default skill, planning rate and preferred quote order with this wallet. Only the bio and portfolio appear on your offers.</small>
 <label>My skill<input name="skill" maxlength="56" value="${esc(pr.skill)}"></label>
 <label>Planning rate (₹/h)<input name="rate" type="number" min="1" max="100000" value="${pr.rate||500}" required></label>
 <label>Show first<select name="priority">${Object.entries({value:'Lowest combined value',cash:'Least cash',hours:'Fewest trade hours',days:'Fastest delivery'}).map(([v,l])=>'<option value="'+v+'" '+(pr.priority===v?'selected':'')+'>'+l+'</option>').join('')}</select></label>
 <label>Experience<input name="bio" maxlength="180" value="${esc(pr.bio)}"></label>
 <label>Portfolio URL<input name="portfolio" type="url" placeholder="https://" maxlength="240" value="${esc(pr.portfolio)}"></label>`,'Save preferences',d=>commit({...d,action:'profile'},tab))
}
$('alerts').onclick=async()=>{
 try{
  if(!alerted&&await Notification.requestPermission()!=='granted')return notice('Allow browser notifications to receive updates.')
  alerted=!alerted
  $('alerts').textContent=alerted?'Disable alerts':'Enable alerts'
  notice(alerted?'Checking for updates while this tab is open.':'Alerts disabled.')
 }catch{notice('This browser cannot display notifications.')}
}
setInterval(async()=>{
 if(!alerted||!state||busy||modal.open||[...document.querySelectorAll('input[type=file]')].some(x=>x.files?.length))return
 const old=state
 try{
  const fresh=await request()
  if(!fresh||state!==old||busy||modal.open||!alerted)return
  if(JSON.stringify(fresh)!==JSON.stringify(old)){
    state=fresh;dashboard()
    notice('Your projects or offers changed.')
    new Notification('Loopact',{body:'An offer or project changed. Open your dashboard to review it.',tag:'loopact'})
  }
 }catch{}
},90000)
async function refresh(){
 if(busy||modal.open)return
 try{state=await request();if(firstLoad&&!draft&&!fromChat&&changes===4&&!editing)applyPrefs();firstLoad=false;dashboard()}catch(e){notice(e.message)}
}
$('newplan').onclick=()=>{editing=null;$('newplan').hidden=true;$('save').textContent='Save and find providers';notice('This will save a new project.')}
let draft=null
try{draft=JSON.parse(sessionStorage.getItem('dealDraft')||'null')}catch{}
const fromChat=location.hash.startsWith('#brief=')
if(fromChat){
 $('brief').value=new URLSearchParams(location.hash.slice(1)).get('brief').slice(0,600)
 history.replaceState(null,'','/deals.html')
 populate({deadline:today(14),cash:0,hours:0,offer:'',tasks:[]});builtBrief='';briefState();$('split').click()
}
else if(draft){$('brief').value=draft.text;populate(draft.plan);builtBrief=draft.builtBrief??draft.text;briefState();show(draft.tab)}
else populate({deadline:today(15),tasks:[{skill:'Landing page',effort:8,fmt:'zip',brief:'Responsive landing page with a working contact link'},{skill:'Logo design',effort:3,fmt:'png',brief:'Transparent logo, minimum 512 by 512 pixels'},{skill:'Digital marketing',effort:5,fmt:'txt',brief:'Launch plan with channels, audience and schedule'}]})
dashboard()
refresh()

ready().then(value=>{hasAI=value;$('suggest').hidden=!value})
$('suggest').onclick=async()=>{
 const id=++changes,brief=$('brief').value
 $('suggest').disabled=true
 try{
  const tasks=await suggest(brief)
  if(changes!==id||brief!==$('brief').value)return notice('Your brief changed. Please retry.')
  populate({tasks})
  $('explain').textContent='On-device AI suggestions. Check the scope and estimates. Your budget and deadline have not changed.'
 }catch{notice('The browser model could not draft tasks. Use Build my plan instead.')}
 finally{$('suggest').disabled=false}
}
