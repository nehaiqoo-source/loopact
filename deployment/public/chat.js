export function ask(isPrivate, counter){
 const dialog=document.querySelector('dialog')
 dialog.innerHTML='<div class="line"><h2>Ask Loopact</h2><button type="button" class="ghost">Close</button></div><p>Fetch.ai · Sandbox uAgents</p><form><label>Ask about your match or request a video quote<input required maxlength="500" value="Can the editor do 60 seconds?"></label><button class="primary">Ask agents</button></form><output class="answer"></output>'
 dialog.showModal()
 dialog.querySelector('.ghost').onclick=()=>dialog.close()
 const form=dialog.querySelector('form'),out=dialog.querySelector('output'),send=form.querySelector('button')
 form.onsubmit=async e=>{
 e.preventDefault();e.stopPropagation();send.disabled=true;out.textContent='Contacting the sandbox agents…'
 try{
 const r=await fetch('/api/negotiate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({history:JSON.parse(sessionStorage.getItem('loopact')||'[]'),text:form.querySelector('input').value})})
 const j=await r.json()
 out.textContent=j.error||j.reply
 const m=j.reply?.match(/(?:Counteroffer|Draft offer): (\d+) seconds/i)
 if(m&&counter&&!j.reply.includes('Sample match')&&!j.reply.includes('Video in this exchange: '+m[1]+' seconds')){
 const review=document.createElement('button');review.textContent='Review '+m[1]+'s counteroffer'
 review.onclick=()=>{dialog.close();counter(Number(m[1]))};out.append(document.createElement('br'),review)
 }
 }catch{out.textContent='Agent connection failed. Please retry.'}finally{send.disabled=false}
 }
}