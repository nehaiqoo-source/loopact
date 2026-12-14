import {ask} from './chat.js'
import {network} from './network.js'
const $=q=>document.querySelector(q), modal=$('dialog'), root=$('#app')
let s,page='Exchange',busy=false
const icon=i=>i?`<i class="icon" style="--url:url(/icons/${i}.svg)"></i>`:''
const btn=(a,t,i='',c='')=>`<button type="button" class="${c}" data-do="${a}" aria-label="${t||a}">${icon(i)}${t}</button>`
const pic=p=>`<img src="/${p.id}.jpg" class="avatar" alt="">`
const desc=v=>v==='Launch video'?s.seconds+'s launch video':v
function pop(title,body){
 modal.innerHTML=`<div class="line"><h2>${title}</h2>${btn('close','','x','ghost')}</div>${body}<p id="err" style="color:#ffadb4"></p>`
 modal.showModal()
}
function profile(p){
 pop(p.name,`<div class="row">${pic(p)}<p>Offers ${desc(p.offer)}<br>Needs ${desc(p.need)}</p></div><hr><p>Sample participant in this public demo.</p>${['proposed','active'].includes(s.status)&&!s.paused?btn('withdraw:'+p.id,'Withdraw '+p.name,'refresh-cw'):''}`)
}
async function run(action,data={}){
 if(busy)return
 busy=true
 try{
 const history=action==='reset'?[]:JSON.parse(sessionStorage.getItem('loopact')||'[]')
 if(action&&action!=='reset')history.push({action,revision:s.revision,...data})
 const r=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({history})})
 const next=await r.json()
 if(!r.ok)throw Error(next.error)
 sessionStorage.setItem('loopact',JSON.stringify(history))
 s=next;modal.close();$('#notice').textContent='';render()
 }catch(e){
 const dest=modal.open?$('#err'):$('#notice')
 dest.textContent=e.message+' '
 const reset=document.createElement('button');reset.textContent='Reset demo';reset.onclick=()=>run('reset');dest.append(reset)
 }finally{busy=false}
}
function activity(all=false){
 return `<section><div class="line bar"><h2>Exchange activity</h2>${all?btn('reset','Reset demo','rotate-ccw','ghost'):btn('Activity','View all','activity','ghost')}</div>${s.events.slice(all?0:-3).reverse().map((e,i)=>`<div class="log row">${icon(i?'check':'activity')}${e}</div>`).join('')}</section>`
}
function render(){
 $('#tabs').innerHTML=['Exchange','Activity','My agent'].map((t,i)=>btn(t,t,['orbit','activity','bot'][i],page===t?'selected':'')).join('')
 const ps=s.people,n=ps.length,me=ps[0],last=ps[n-1],pro=s.status==='proposed',active=s.status==='active'
 const title=s.paused?'Paused':({proposed:'Review proposal',searching:'No match yet',active:'In progress',completed:'Completed'})[s.status]
 const stage=pro?'approve':s.delivered.length<n?'deliver':'accept'
 const done=s[stage+'d']||s[stage+'ed']
 const header=`<div class="line"><div><h1>${page==='Exchange'?'Exchange workspace':page}</h1><p>${page==='Exchange'?'Review your skill exchange and coordinate the handoff.':'Public demo · Ankit'}</p></div><div class="row wrap">${btn('ask','Ask agent','bot')}${btn('new','New request','plus','primary')}</div></div>`
 if(page!=='Exchange'){
 root.innerHTML=header+'<br>'+(page==='Activity'?activity(true):`<section class="side"><h2>Matching preferences</h2><p>Offer · ${me.offer}<br>Request · ${me.need}<br>Time budget · ${s.hours} hours<br>Video target · ${s.preferred}s, minimum ${s.minimum}s</p><p>The demo matcher checks direct swaps first, then searches for a three-person loop. It uses sample profiles. Use Ask agent for a draft video quote.</p><div class="row">${btn('new','Edit request','settings-2') }${btn('reset','Reset demo','rotate-ccw')}</div></section>`)
 return}
 const members=ps.map((p,i)=>`<div class="face">${pic(p)}<span>${p.name}${i?'':' (you)'}</span>${done.includes(p.id)?'<span class="spacer"></span><span class="mint">'+icon('check')+'</span>':btn(stage+':'+p.id,pro?'Approve':stage==='deliver'?'Mark submitted':'Accept work')}</div>`).join('')
 const box=(give,v,sub)=>`<div class="box"><div class="row ${give?'purple':'mint'}">${icon(give?'arrow-up-right':'arrow-down-left')} You ${give?'give':'receive'}</div><b>${desc(v)}</b><small>${sub}</small></div>`
 root.innerHTML=header+`<div class="layout"><section class="map"><div class="bar line"><h2>${n===3?'Three-way loop':n===2?'Direct swap':'Match search'}</h2><span class="spacer"></span><small>${n} ${n===1?'person':'people'}</small>${btn('expand','','expand','ghost')}</div><div id="graph"></div></section>
 <section class="side"><div class="line"><h2>${title}</h2><span class="pill">v${s.revision}</span></div>
 <div>${box(true,me.offer,(n>1?'For '+ps[1].name+' · ':'')+s.hours+'h available') }${box(false,me.need,n>1?'From '+last.name:'Awaiting a compatible offer')}</div>
 ${s.paused?'<p>A participant withdrew. Delivery is paused for review.</p>':n===1?'<p>'+s.events.at(-1)+'</p>'+btn('new','Change request'):s.status==='completed'?'<p class="mint">Everyone accepted their delivery.</p>'+btn('reset','Restart demo'):`<div><div class="line"><b>${pro?'Approvals':stage==='deliver'?'Submissions':'Accepted deliveries'}</b><small>${done.length} of ${n}</small></div><p>Demo controls for each participant</p>${members}</div>
 ${pro?`<div class="actions">${ps.some(p=>p.offer==='Launch video')?btn('counter','Counteroffer','settings-2','primary'):''}${btn('withdraw:'+last.id,'Withdraw '+last.name,'refresh-cw','ghost')}</div>`:'<small>Demo tracks delivery status only.</small>'}`}
 </section></div>`+activity()
 $('#graph').append(network(ps,s.seconds,profile))
}
function form(action){
 const counter=action==='counter'
 const select=(key,label)=>`<label>${label}<select name="${key}">${['Landing page','Logo design','Launch video'].map(v=>`<option ${s.people[0][key]===v?'selected':''}>${v}</option>`).join('')}</select></label>`
 const num=(key,label,val,min,max)=>`<label>${label}<input type="number" name="${key}" required value="${val}" min="${min}" max="${max}"></label>`
 pop(counter?'Counteroffer':'New request',`<form><p>${counter?'Changing the video length clears all approvals.':'A new search replaces the current demo exchange.'}</p>${counter?'':select('offer','I can offer')+select('need','I need')+num('hours','Hours available',s.hours,1,168)}<div id="video">${num('seconds','Video length in seconds',counter?s.seconds:s.preferred,counter?s.minimum:1,60)}${counter?'':num('minimum','Minimum seconds',s.minimum,1,60)}</div><button class="primary">${counter?'Send counteroffer':'Find a match'}</button></form>`)
 const f=$('form')
 if(!counter){f.onchange=()=>$('#video').hidden=![f.offer.value,f.need.value].includes('Launch video');f.onchange()}
 f.onsubmit=e=>{e.preventDefault();run(action,Object.fromEntries([...new FormData(f)].map(([k,v])=>[k,isNaN(+v)?v:+v])))}
}
document.onclick=e=>{
 const b=e.target.closest('button');if(!b)return
 if(b.id==='me')return profile(s.people[0])
 if(!b.dataset.do)return
 const [a,id]=b.dataset.do.split(':')
 if(['Exchange','Activity','My agent'].includes(a)){page=a;render();return}
 if(a==='ask')return ask(false,sec=>{form('counter');$('input[name=seconds]').value=sec})
 if(a==='close')return modal.close()
 if(a==='expand'){const big=$('.map').classList.toggle('full');b.innerHTML=icon(big?'shrink':'expand');return}
 if(a==='new'||a==='counter')return form(a==='new'?'search':a)
 if(a==='reset'||a==='withdraw')return pop(a==='reset'?'Reset this demo?':'Withdraw '+id[0].toUpperCase()+id.slice(1)+'?',`<p>${a==='reset'?'This replaces the current exchange.':s.status==='active'?'This pauses the active exchange.':'All approvals will be cleared. The matcher will look for another eligible loop if possible.'}</p><br>${btn('confirm:'+a+(id?':'+id:''),'Confirm','','primary')}`)
 if(a==='confirm'){page='Exchange';return run(id,{id:b.dataset.do.split(':')[2]})}
 run(a,{id})
}
document.onkeydown=e=>{if(e.key==='Escape'&&!modal.open&&$('.map.full'))$('[data-do=expand]').click()}
document.addEventListener('submit',()=>page='Exchange')
run()