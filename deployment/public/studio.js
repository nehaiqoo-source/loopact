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
 $('graph').replaceChildren(network(group,0,p=>{$('result').textContent=p.name+' · Offers '+p.offer+' and needs '+p.need+'.'}))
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
$('trade').onsubmit=async e=>{
 e.preventDefault()
 const members=rows(),id=++generation,out=$('result')
 $('run').disabled=true
 $('stage').textContent='Negotiating'
 out.textContent='Fetch.ai agents are comparing the hours each person can give and accept…'
 if(innerWidth<850)out.scrollIntoView({behavior:'smooth',block:'center'})
 try{
  const result=await api({members})
  if(id!==generation)return
  if(result.status!=='proposed'||result.people.length!==members.length){
   $('stage').textContent='No agreement'
   out.textContent=members.at(-1).hours<members[0].floor?'Your minimum is '+members[0].floor+'h. The last partner can offer only '+members.at(-1).hours+'h. Try changing one of those limits.':'Choose a different skill for each participant so the full group can trade.'
   return
  }
  $('stage').textContent='Proposed'
  out.innerHTML='<b></b>'
  out.firstChild.textContent='You give '+result.effort[0]+'h and receive '+result.effort.at(-1)+'h.'
  result.people.forEach((p,i)=>{
   const row=document.createElement('div')
   row.textContent=p.name+' → '+result.people[(i+1)%members.length].name+' · '+p.offer+' · '+result.effort[i]+'h'
   out.append(row)
  })
  const link=document.createElement('a');link.href=result.draft;link.textContent='Review my request with ASI Wallet ↗';out.append(link)
 }catch(err){if(id===generation){$('stage').textContent='Try again';out.textContent=err.message}}
 finally{$('run').disabled=false}
}
partners()
