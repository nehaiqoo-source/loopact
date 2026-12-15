import {hourCheck} from './fairness.js'
import {network} from './network.js'
const $=id=>document.getElementById(id)
const names=['You','Mira','Sam','Zoe','Kai']
let generation=0
const num=id=>Number($(id).value)
function rows(){
 const skills=[$('give').value,...Array.from(document.querySelectorAll('.peer input[type=text]'),el=>el.value)]
 return skills.map((offer,i)=>({offer,need:skills.at(i-1),name:names[i],isMe:i===0,hours:i?num('h'+i):num('cap'),target:i?4:num('target'),floor:i?1:num('floor')}))
}
function reset(){
 generation++
 const group=rows()
 $('stage').textContent='Draft'
 const info=document.createElement('p')
 info.id='partnerInfo'
 info.setAttribute('aria-live','polite')
 $('partnerInfo')?.remove()
 $('graph').after(info)
 $('graph').replaceChildren(network(group,0,p=>{info.textContent=p.name+' · Offers '+p.offer+' and needs '+p.need+'.'}))
 $('result').textContent='Each partner asks for four hours and accepts at least one. Your agent uses your own limits.'
}
function partners(){
 const n=num('size')
 const used=[$('give').value,$('get').value].map(x=>x.trim().toLowerCase())
 const suggestions=['Copywriting','Illustration','Python development','Photography','SEO','Music production'].filter(x=>!used.includes(x.toLowerCase()))
 $('partners').innerHTML='<small>Sample partner · Skill offered · Hours</small>'
 for(let i=1;i<n;i++){
  const el=document.createElement('div')
  el.className='peer'
  el.innerHTML=`<span>${names[i]}</span><input type="text" maxlength="56" required aria-label="${names[i]} offers" id="s${i}"><input aria-label="${names[i]} hours" type="number" min="1" max="168" required id="h${i}" value="${[0,4,2,5,3][i]}">`
  $('partners').append(el)
  $('s'+i).value=i===n-1?$('get').value:suggestions[i-1]
 }
 $('run').textContent='Negotiate with '+n+' agents'
 reset()
}
$('size').onchange=partners
$('trade').oninput=e=>{
 const last=$('s'+(num('size')-1))
 if(e.target===$('get'))last.value=$('get').value
 if(e.target===last)$('get').value=last.value
 reset()
}
async function api(body){
 const response=await fetch('/api/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 if(response.status>=500)throw Error('The agents could not finish the quote. Please try again.')
 if(!response.ok)throw Error('Check your skills and limits. Use two different skills and set the minimum below or equal to the target.')
 return response.json()
}
$('prompt').onsubmit=async e=>{
 e.preventDefault()
 try{
  const entry=$('prompt').querySelector('input'), text=entry.value, key=generation
  const data=await api({text})
  if(key!==generation||text!==entry.value)return
  $('give').value=data.offer;$('get').value=data.need;$('cap').value=data.hours
  partners()
 }catch{$('prompt').querySelector('input').setCustomValidity('Try “Photography → SEO” or “I offer photography and need SEO”.');$('prompt').reportValidity()}
}
$('prompt').oninput=e=>e.target.setCustomValidity('')
$('trade').onsubmit=e=>{e.preventDefault();negotiate()}
async function negotiate(previous=null,sample=false){
 const members=rows(),id=++generation,out=$('result')
 $('run').disabled=$('sample').disabled=true
 $('stage').textContent='Negotiating'
 out.textContent='Fetch.ai agents are comparing the hours each person can give and accept…'
 if(innerWidth<850 && !sample)out.scrollIntoView({block:'center'})
 try{
  const result=await api({members})
  if(id!==generation)return
  if(result.status!=='proposed'||result.people.length!==members.length){
   $('stage').textContent='No agreement'
   out.textContent=members.at(-1).hours<members[0].floor?'Your minimum is '+members[0].floor+'h. The last partner can offer only '+members.at(-1).hours+'h. Try changing one of those limits.':'Choose a different skill for each participant so the full group can trade.'
   return
  }
  $('stage').textContent='Proposed'
  const panel=hourCheck(result.people,result.effort)
  out.replaceChildren(panel)
  if(previous){
   const before=document.createElement('p')
   before.textContent='Previous proposal · Give '+previous[0]+'h, receive '+previous.at(-1)+'h.'
   panel.prepend(before)
  }
  const give=result.effort[0], get=result.effort.at(-1)
  if(give!==get){
   const options=document.createElement('div')
   options.hidden=true
   const button=(parent,text,handle)=>{
    const el=document.createElement('button')
    el.type='button'
    el.textContent=text
    el.onclick=handle
    parent.append(el)
    return el
   }
   const toggle=button(panel,'Rebalance deal',()=>{
    options.hidden=!options.hidden
    toggle.setAttribute('aria-expanded',String(!options.hidden))
   })
   toggle.setAttribute('aria-expanded','false')
   panel.append(options)
   const retry=(field,hours)=>{
    $(field).value=hours
    negotiate(result.effort)
   }
   const last=members.at(-1)
   if(give>get){
    button(options,'Reduce my offer to '+get+'h',()=>retry('cap',get))
    if(last.hours>get){
     const ask=Math.min(give,last.hours)
     button(options,'Request '+ask+'h from '+last.name,()=>retry('target',ask))
    }else options.append(last.name+' can offer at most '+last.hours+'h.')
   }else{
    const ask=Math.max(give,members[0].floor)
    if(ask<get)button(options,'Request '+ask+'h instead',()=>retry('target',ask))
    if(give<members[1].target)button(options,'Increase my offer to '+Math.min(members[1].target,get)+'h',()=>retry('cap',Math.min(members[1].target,get)))
    if(!options.childElementCount)options.append('Your minimum and the next person’s target prevent a closer match.')
   }
   button(options,'Keep current terms',()=>{toggle.click();toggle.focus()})
  }
  const routes=document.createElement('details')
  routes.innerHTML='<summary>Who delivers what</summary>'
  out.append(routes)
  result.people.forEach((p,i)=>{
   const row=document.createElement('div')
   row.textContent=p.name+' → '+result.people[(i+1)%members.length].name+' · '+p.offer+' · '+result.effort[i]+'h'
   routes.append(row)
  })
  const link=document.createElement('a');link.href=result.draft;link.textContent='Review my request with ASI Wallet ↗';out.append(link)
  if(previous || panel.getBoundingClientRect().bottom>innerHeight)panel.scrollIntoView({block:'center'})
 }catch(err){if(id===generation){$('stage').textContent='Try again';out.textContent=err.message}}
 finally{$('run').disabled=$('sample').disabled=false}
}
// Save the original draft once, even if the visitor repeats the sample.
let savedTerms=null
$('sample').onclick=()=>{
 if(!savedTerms){
  savedTerms={size:$('size').value,fields:Array.from($('trade').querySelectorAll('input'),el=>[el.id,el.value])}
 }
 $('size').value='5'
 $('trade').reset()
 partners()
 $('sampleNote').hidden=false
 $('graph').scrollIntoView({block:'center'})
 negotiate(null,true)
}
$('restore').onclick=()=>{
 $('size').value=savedTerms.size
 partners()
 for(const [id,value] of savedTerms.fields)$(id).value=value
 savedTerms=null
 $('sampleNote').hidden=true
 reset()
 $('give').focus()
}
partners()
